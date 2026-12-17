#!/usr/bin/env python3
"""Headless UR-SOURCE framework mods (extracted from UR-SOURCE/src/tkui/tool.py).

Patches framework.jar, services.jar, miui-framework.jar, and miui-services.jar
with Linux-safe path resolution, parallel baksmali/smali execution, and
fail-fast JAR integrity checks. Zero tkinter / GUI dependencies.
"""

from __future__ import annotations

import glob
import os
import pathlib
import re
import shutil
import stat
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# <repo_root> = three levels above src/core/framework_mods.py
cwd_path = str(Path(__file__).resolve().parent.parent.parent)


# --- Helpers & constants from UR-SOURCE/src/tkui/tool.py ---

def _tk_find_first_by_name(root: str, name: str):
    """Return the first path (file or folder) named ``name`` found inside
    ``root`` via os.walk, or ``None`` if ``root`` is missing/empty.

    Mirrors the helper of the same name in UsagiBuildRom.py so the auto
    pack framework flow has a single way to locate framework jars inside
    a freshly unpacked project tree.
    """
    if not root or not os.path.isdir(root):
        return None
    for dirpath, _dirnames, filenames in os.walk(root):
        if name in filenames:
            return os.path.join(dirpath, name)
    return None


_AUTO_PACK_FRAMEWORK_JARS = (
    'smali.jar',
    'baksmali.jar',
)
_AUTO_PACK_FRAMEWORK_TARGET_JARS = (
    'framework.jar',
    'services.jar',
    'miui-framework.jar',
    'miui-services.jar',
)


_BUILD_PROP_ANDROID_KEYS = (
    "ro.build.version.release",
    "ro.system.build.version.release",
)

_UR_INFO_ROM_KEYS = (
    # Vendor (dlkm) keys drive the most user-visible info on modern
    # HyperOS / Mi ROMs because Xiaomi ships the OEM's marketing name
    # (e.g. "Xiaomi 17 Ultra") and the incremental build number in
    # ``vendor_dlkm/etc/build.prop`` instead of the AOSP defaults.
    "ro.product.vendor_dlkm.marketname",
    "ro.product.name_for_attestation",
    "ro.vendor_dlkm.build.version.incremental",
    "ro.vendor_dlkm.build.version.release",
)

_UR_INFO_ROM_OUTPUT_NAME = "UR_INFO_ROM.txt"

_BUILD_PROP_ODM_KEYS = (
    "ro.product.odm.brand",
    "ro.product.odm.device",
    "ro.product.odm.model",
    "ro.product.odm.marketname",
    "ro.mi.os.version.incremental",
)

_BUILD_PROP_ALL_KEYS = _BUILD_PROP_ODM_KEYS + _BUILD_PROP_ANDROID_KEYS


def _parse_build_prop_file(path):
    """Parse a single ``build.prop`` into a ``{key: value}`` dict.

    Skips comments (``#``) and empty lines, trims surrounding whitespace and
    strips optional quotes from the value. Returns ``{}`` on any I/O error so
    the caller can keep walking other files without aborting.
    """
    props = {}
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                if not key:
                    continue
                value = value.strip().strip("'").strip('"').strip()
                props[key] = value
    except Exception:
        return {}
    return props


def _collect_build_prop(project_dir):
    """Walk ``project_dir`` for ``build.prop`` files and return an aggregated
    ``{key: value}`` dict that follows the "first-write-wins" rule.

    The first ``build.prop`` yielded by ``os.walk`` (alphabetical order, so
    ``odm/`` is visited before ``system/`` before ``vendor/``) sets the value
    for each key; later occurrences are ignored. This matches the
    ``UsagiBuildRom`` semantics where Xiaomi's OEM overrides in
    ``odm/build.prop`` take precedence over ``system/build.prop`` defaults.
    """
    aggregated = {}
    if not project_dir or not os.path.isdir(project_dir):
        return aggregated
    found_any_file = False
    for root, _dirs, files in os.walk(project_dir):
        if "build.prop" not in files:
            continue
        found_any_file = True
        props = _parse_build_prop_file(os.path.join(root, "build.prop"))
        for key in _BUILD_PROP_ALL_KEYS:
            if key not in aggregated and props.get(key):
                aggregated[key] = props[key]
    return aggregated if found_any_file else {}


def get_android_release(project_dir=None):
    """Return the Android release version of the ROM inside ``project_dir``.

    Resolution order:
      1. ``ro.system.build.version.release`` (modern AOSP / HyperOS).
      2. ``ro.build.version.release`` (legacy AOSP).

    Lookup walks every ``build.prop`` under ``project_dir`` so the value is
    captured from whichever partition the vendor populated first (typically
    ``odm/build.prop`` for Xiaomi). When ``project_dir`` is ``None`` we fall
    back to ``project_manger.current_work_path()`` so other call sites in
    this module can simply do ``get_android_release()``.
    """
    if not project_dir:
        try:
            project_dir = project_manger.current_work_path()
        except Exception:
            return None
    if not project_dir:
        return None
    aggregated = _collect_build_prop(project_dir)
    for key in _BUILD_PROP_ANDROID_KEYS:
        value = aggregated.get(key)
        if value:
            return value
    return None


def _android_version_tuple(release):
    """Parse ``"14"`` / ``"13.0"`` / ``"16"`` into a ``(major, minor)`` tuple.

    Returns ``(0, 0)`` when the value cannot be parsed so callers can fall
    back to "unknown Android" branches instead of crashing.
    """
    if not release:
        return (0, 0)
    try:
        parts = release.split(".")
        major = int(parts[0])
        minor = int(parts[1]) if len(parts) > 1 else 0
        return (major, minor)
    except (ValueError, IndexError):
        return (0, 0)


def _handle_disable_signature_verification(work_dir, settings):
    """Patch the framework so APKs without a valid signature can be installed.

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Branches on the Android release reported by ``build.prop``:

      * Android 16 -> ``disable_signature_verification_a16``
      * Android 15 -> ``disable_signature_verification_a15``
      * Android 14 -> ``disable_signature_verification_a14``
      * older      -> ``disable_signature_verification_legacy``

    The Android-16 entry point is mandatory because ART 16+ ships a new
    verifier pipeline (``VerityDecl`` + ``fs-verity`` hooks in
    ``PackageManagerService``) that the older entry points cannot reach.
    """
    release = get_android_release(work_dir)
    major, _minor = _android_version_tuple(release)
    if major >= 16:
        target = "disable_signature_verification_a16"
    elif major == 15:
        target = "disable_signature_verification_a15"
    elif major == 14:
        target = "disable_signature_verification_a14"
    else:
        target = "disable_signature_verification_legacy"
    target_fn = globals().get(target)
    if target_fn is None:
        print(f'[auto_pack_framework] {target} not defined; skipping signature-verification patch')
        return
    try:
        target_fn(work_dir, settings)
    except Exception as exc:
        print(f'[auto_pack_framework] {target} failed: {exc}')


def _handle_disable_flag_secure(work_dir, settings):
    """Patch the framework to allow FLAG_SECURE to be bypassed.

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Branches on the Android release reported by ``build.prop``:

      * Android 16 -> ``disable_flag_secure_a16``
      * Android 15 -> ``disable_flag_secure_a15``
      * Android 14 -> ``disable_flag_secure_a14``
      * older      -> ``disable_flag_secure_legacy``
    """
    release = get_android_release(work_dir)
    major, _minor = _android_version_tuple(release)
    if major >= 16:
        target = "disable_flag_secure_a16"
    elif major == 15:
        target = "disable_flag_secure_a15"
    elif major == 14:
        target = "disable_flag_secure_a14"
    else:
        target = "disable_flag_secure_legacy"
    target_fn = globals().get(target)
    if target_fn is None:
        print(f'[auto_pack_framework] {target} not defined; skipping FLAG_SECURE patch')
        return
    try:
        target_fn(work_dir, settings)
    except Exception as exc:
        print(f'[auto_pack_framework] {target} failed: {exc}')


def _handle_fix_theme_reset(work_dir, settings):
    """Remove smali lines from nearest ``.line`` down to DRM broadcast call.

    Routed by :data:`_framework_handlers`. Operates on
    ``<work_dir>/Source/miui_services_unpacked/smali_classes/com/android/server/am/
    ActivityManagerServiceImpl.smali``: finds the broadcast call
    ``Lmiui/drm/DrmBroadcast;->broadcast()V`` then walks backwards to the
    nearest line that mentions ``.line`` and removes that inclusive range.
    """
    target_file = os.path.join(
        work_dir,
        "Source",
        "miui_services_unpacked",
        "smali_classes",
        "com", "android", "server", "am",
        "ActivityManagerServiceImpl.smali",
    )
    if not os.path.isfile(target_file):
        target_file = _find_smali(
            os.path.join(work_dir, "Source", "miui_services_unpacked"),
            "ActivityManagerServiceImpl.smali",
        ) or target_file

    print(f"\n[fix_theme_reset] Target")

    if not os.path.isfile(target_file):
        print(f"\n[ERROR] File not found: {target_file}")
        return

    try:
        with open(target_file, "r", encoding="utf-8") as fh:
            lines = fh.read().splitlines(True)
    except Exception as exc:
        print(f"\n[ERROR] Failed to read {target_file}: {exc}")
        return

    broadcast_idx = -1
    for idx, line in enumerate(lines):
        if "Lmiui/drm/DrmBroadcast;->broadcast()V" in line:
            broadcast_idx = idx
            break

    if broadcast_idx == -1:
        print("\n[ERROR] No 'Lmiui/drm/DrmBroadcast;->broadcast()V' line found")
        return

    line_marker_idx = -1
    for idx in range(broadcast_idx, -1, -1):
        if "line" in lines[idx]:
            line_marker_idx = idx
            break

    if line_marker_idx == -1:
        print("\n[ERROR] Found broadcast line but no '.line' marker above it")
        return

    del lines[line_marker_idx: broadcast_idx + 1]

    try:
        with open(target_file, "w", encoding="utf-8") as fh:
            fh.writelines(lines)
        removed = broadcast_idx - line_marker_idx + 1
        print(f"\n[OK] Removed {removed} line(s) from {os.path.basename(target_file)}")
    except Exception as exc:
        print(f"\n[ERROR] Failed to write {target_file}: {exc}")


def _handle_fix_notification(work_dir, settings):
    """Fix notification delay by patching smali to force IS_INTERNATIONAL_BUILD=true
    and CN_MODEL=false.

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Branches on the Android release reported by ``build.prop``:

      * Android 14+ -> ``fix_notification_a16`` (broader A15/A16 HyperOS patch)
      * older       -> ``fix_notification``     (legacy 3 files + PolicyManager.smali)
    """
    release = get_android_release(work_dir)
    major, _minor = _android_version_tuple(release)
    if major >= 14:
        target = "fix_notification_a16"
    else:
        target = "fix_notification"
    target_fn = globals().get(target)
    if target_fn is None:
        print(f'[auto_pack_framework] {target} not defined; skipping notification fix')
        return
    try:
        target_fn(work_dir, settings)
    except Exception as exc:
        print(f'[auto_pack_framework] {target} failed: {exc}')


_UR_BUILD_SMALI_SRC = ("bin", "notification", "Build.smali")

_UR_PATTERN_IS_INTL = re.compile(
    r'(sget-boolean\s+)([vp][0-9]+),\s+Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z'
)


def _ur_resolve_build_smali_src():
    """Return path to ``bin/notification/Build.smali`` across known base roots, or None."""
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], *_UR_BUILD_SMALI_SRC))
    _here = os.path.abspath(__file__)
    candidates.append(os.path.join(os.path.dirname(os.path.dirname(_here)), *_UR_BUILD_SMALI_SRC))
    candidates.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_here))), *_UR_BUILD_SMALI_SRC))
    return next((p for p in candidates if os.path.isfile(p)), None)


def _ur_patch_smali_file(file_path):
    """Apply the patcher.sh replacements to one smali file.

    Mirrors the three ``sed`` calls used by patch_miuisv / patch_miuifw /
    patch_powerkeeper:
      * IS_INTERNATIONAL_BUILD -> Lmiui/hyperur/Build;->IS_UR_BUILD
      * ro.product.mod_device  -> ro.product.ur_device
      * "CN"                   -> "UR"

    Returns ``(intl_count, mod_dev_count, cn_count)``, or ``None`` when unchanged.
    """
    with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
        original = fh.read()

    mod_dev_count = original.count("ro.product.mod_device")
    cn_count = original.count('"CN"')
    content, intl_count = _UR_PATTERN_IS_INTL.subn(
        r'\1\2, Lmiui/hyperur/Build;->IS_UR_BUILD:Z', original
    )
    content = content.replace("ro.product.mod_device", "ro.product.ur_device")
    content = content.replace('"CN"', '"UR"')

    if content == original:
        return None
    with open(file_path, "w", encoding="utf-8", errors="ignore", newline="") as fh:
        fh.write(content)
    return (intl_count, mod_dev_count, cn_count)


def _ur_resolve_smali(dex_dirs, rel_path):
    """Return every existing ``<dex_dir>/<rel_path>`` (bash ``smali*/rel`` glob)."""
    parts = rel_path.split("/")
    return [
        os.path.join(d, *parts)
        for d in dex_dirs
        if os.path.isfile(os.path.join(d, *parts))
    ]


_UR_PATTERN_IS_INTL_SYSTEMUI = re.compile(
    r'(sget-boolean\s+)([vp][0-9]+),\s+'
    r'L(?:miui/os/Build|com/miui/utils/configs/MiuiConfigs);->IS_INTERNATIONAL_BUILD:Z'
)


def _ur_patch_systemui_smali_file(file_path):
    """Apply the patch_systemui replacements (bin/patcher.sh) to one smali file.

    Only rewrites IS_INTERNATIONAL_BUILD reads, from both
    ``Lmiui/os/Build;`` and ``Lcom/miui/utils/configs/MiuiConfigs;``, to
    ``Lmiui/hyperur/Build;->IS_UR_BUILD``. Unlike the other targets it does
    not touch ``ro.product.mod_device`` or ``"CN"``.

    Returns the number of references replaced, or ``None`` when unchanged.
    """
    with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
        original = fh.read()

    content, intl_count = _UR_PATTERN_IS_INTL_SYSTEMUI.subn(
        r'\1\2, Lmiui/hyperur/Build;->IS_UR_BUILD:Z', original
    )
    if intl_count == 0:
        return None
    with open(file_path, "w", encoding="utf-8", errors="ignore", newline="") as fh:
        fh.write(content)
    return intl_count


def _ur_patch_smali_tree(dex_dirs, rel_paths, label, patch_fn=None):
    """Patch ``rel_paths`` across ``dex_dirs``. Returns (files, lines) patched.

    ``patch_fn`` defaults to :func:`_ur_patch_smali_file`.
    """
    if patch_fn is None:
        patch_fn = _ur_patch_smali_file
    total_files = 0
    total_lines = 0
    for rel in rel_paths:
        matches = _ur_resolve_smali(dex_dirs, rel)
        if not matches:
            print(f"[WARN] {label}: not found {rel}")
            continue
        for path in matches:
            try:
                result = patch_fn(path)
            except Exception as exc:
                print(f"[ERROR] {label}: failed {rel}: {exc}")
                continue
            if result is None:
                print(f"[SKIP] {label}: no changes in {rel}")
            elif isinstance(result, tuple):
                intl_count, mod_dev_count, cn_count = result
                total_files += 1
                total_lines += intl_count
                print(
                    f"[OK] {label}: patched {rel} "
                    f"(intl={intl_count}, mod_device={mod_dev_count}, CN={cn_count})"
                )
            else:
                total_files += 1
                total_lines += result
                print(f"[OK] {label}: patched {rel} ({result} IS_INTERNATIONAL_BUILD)")
    return total_files, total_lines


def _ur_copy_build_smali(dest_dex_dir, label):
    """Copy ``bin/notification/Build.smali`` -> ``<dest_dex_dir>/miui/hyperur/Build.smali``."""
    src = _ur_resolve_build_smali_src()
    if src is None:
        print(f"[ERROR] {label}: source not found bin/notification/Build.smali")
        return False
    if not os.path.isdir(dest_dex_dir):
        print(f"[ERROR] {label}: dex dir not found {dest_dex_dir}")
        return False
    dest_dir = os.path.join(dest_dex_dir, "miui", "hyperur")
    try:
        os.makedirs(dest_dir, exist_ok=True)
        shutil.copy2(src, os.path.join(dest_dir, "Build.smali"))
        print(f"[OK] {label}: copied Build.smali -> {dest_dir}")
        return True
    except Exception as exc:
        print(f"[ERROR] {label}: failed to copy Build.smali -> {dest_dir}: {exc}")
        return False


def _ur_dex_dirs(root, pattern):
    """Sorted ``smali*`` dex directories under ``root`` matching ``pattern``."""
    return sorted(
        d for d in glob.glob(os.path.join(root, pattern)) if os.path.isdir(d)
    )


# Relative class paths taken from patch_miuisv in bin/patcher.sh
_UR_MIUI_SERVICES_CLASSES = (
    "com/android/server/am/ActivityManagerServiceImpl.smali",
    "com/android/server/am/BroadcastQueueModernStubImpl.smali",
    "com/android/server/am/MiProcessTracker.smali",
    "com/android/server/am/MutableActivityManagerShellCommandStubImpl.smali",
    "com/android/server/am/PreStartFeedbackImpl.smali",
    "com/android/server/am/ProcessManagerService.smali",
    "com/android/server/am/ProcessPolicy.smali",
    "com/android/server/am/ProcessSceneCleaner.smali",
    "com/android/server/audio/AudioServiceStubImpl.smali",
    "com/android/server/clipboard/ClipboardChecker.smali",
    "com/android/server/clipboard/ClipboardServiceStubImpl.smali",
    "com/android/server/devicepolicy/DevicePolicyManagerServiceStubImpl.smali",
    "com/android/server/input/InputManagerServiceStubImpl.smali",
    "com/android/server/inputmethod/InputMethodManagerServiceImpl.smali",
    "com/android/server/inputmethod/SogouInputMethodSwitcher.smali",
    "com/android/server/job/JobServiceContextImpl.smali",
    "com/android/server/location/gnss/datacollect/GnssEventTrackingImpl.smali",
    "com/android/server/location/gnss/enhance/EnhanceUtils.smali",
    "com/android/server/location/gnss/gnssSelfRecovery/Utils.smali",
    "com/android/server/location/gnss/operators/GnssForKtCustomImpl.smali",
    "com/android/server/location/gnss/GnssLocationProviderImpl.smali",
    "com/android/server/location/util/GnssCustFeatureHelper.smali",
    "com/android/server/location/GnssCollectDataImpl.smali",
    "com/android/server/location/MiuiBlurLocationManagerImpl.smali",
    "com/android/server/notification/NotificationManagerServiceImpl.smali",
    "com/android/server/pm/PackageManagerServiceImpl.smali",
    "com/android/server/policy/MiuiShortcutTriggerHelper$ShortcutSettingsObserver.smali",
    "com/android/server/wm/ActivityTaskSupervisorImpl.smali",
    "com/android/server/wm/MiuiSplitInputMethodImpl.smali",
    "com/android/server/wm/WindowManagerServiceImpl.smali",
    "com/android/server/DeviceIdleControllerStubImpl.smali",
    "com/miui/server/greeze/PolicyManager.smali",
    "com/miui/server/security/AppBehaviorService.smali",
    "com/miui/server/smartpower/policy/SmartArtRuntimePolicy.smali",
    "com/miui/server/smartpower/FlingOptimizeManager.smali",
    "com/miui/server/turbosched/TurboSchedManagerService.smali",
    "com/xiaomi/NetworkBoost/slaservice/GameLatencyPredict.smali",
    "com/xiaomi/NetworkBoost/slaservice/SLAAppLib.smali",
    "com/xiaomi/NetworkBoost/slaservice/SLAAppLib$2.smali",
    "miui/app/ActivitySecurityHelper.smali",
)

# Relative class paths taken from patch_miuifw in bin/patcher.sh
_UR_MIUI_FRAMEWORK_CLASSES = (
    "android/app/AppOpsManagerInjector.smali",
    "android/inputmethodservice/InputMethodServiceInjector.smali",
    "android/view/inputmethod/InputMethodManagerStubImpl.smali",
    "com/android/internal/os/AnrEnhanceImpl.smali",
    "com/miui/mishare/app/NearbyUtils.smali",
    "miui/hardware/input/shortcut/ShortcutFunctionManager.smali",
    "miui/util/font/SymlinkUtils.smali",
    "miui/util/font/MultiLangHelper.smali",
)


def fix_notification_a16(work_dir, settings=None):
    """Android 15/16 HyperOS variant, port of patch_miuisv + patch_miuifw (bin/patcher.sh).

    * Fails safely before modifying any smali if ``bin/notification/Build.smali``
      cannot be found (prevents ClassNotFoundException / bootloop).
    * Patches the class lists under ``miui_services_unpacked/smali*`` and
      ``miui_framework_unpacked/smali*`` (IS_INTERNATIONAL_BUILD -> IS_UR_BUILD,
      mod_device -> ur_device, "CN" -> "UR").
    * Drops the DrmBroadcast call span (``getInstance`` .. ``broadcast()V``)
      in ActivityManagerServiceImpl.
    * Copies ``bin/notification/Build.smali`` into
      ``<dex_dirs[0]>/miui/hyperur/`` of both jars.
    """
    print(f"\n[fix_notification_a16]")

    if _ur_resolve_build_smali_src() is None:
        print("\n[ERROR] fix_notification_a16: không tìm thấy bin/notification/Build.smali - hủy patch để tránh bootloop")
        return

    total_files = 0
    total_lines = 0

    targets = (
        ("miui-services", os.path.join(work_dir, "Source", "miui_services_unpacked"),
         _UR_MIUI_SERVICES_CLASSES),
        ("miui-framework", os.path.join(work_dir, "Source", "miui_framework_unpacked"),
         _UR_MIUI_FRAMEWORK_CLASSES),
    )

    for label, root, classes in targets:
        if not os.path.isdir(root):
            print(f"\n[ERROR] {label}: directory not found {root}")
            continue
        dex_dirs = _ur_dex_dirs(root, "smali*")
        if not dex_dirs:
            print(f"\n[WARN] {label}: no smali* dex dirs found in {root}")
            continue
        print(f"\n[*] Patching {label} at: {root}")
        files, lines = _ur_patch_smali_tree(dex_dirs, classes, label)
        total_files += files
        total_lines += lines
        _ur_copy_build_smali(dex_dirs[0], label)

    # Remove DrmBroadcast getInstance(...) -> broadcast()V block safely (no hardcoded line count)
    services_root = os.path.join(work_dir, "Source", "miui_services_unpacked")
    for ams_path in _ur_resolve_smali(
        _ur_dex_dirs(services_root, "smali*"),
        "com/android/server/am/ActivityManagerServiceImpl.smali",
    ):
        try:
            with open(ams_path, "r", encoding="utf-8", errors="ignore") as fh:
                lines_in = fh.read().split("\n")
            lines_out = []
            removed = 0
            i = 0
            while i < len(lines_in):
                if "Lmiui/drm/DrmBroadcast;->getInstance" in lines_in[i]:
                    end_idx = -1
                    for j in range(i, min(i + 9, len(lines_in))):
                        cur = lines_in[j].strip()
                        if j > i and (cur.startswith(".end method") or cur.startswith(".line ")):
                            break
                        if "Lmiui/drm/DrmBroadcast;->broadcast()V" in lines_in[j]:
                            end_idx = j
                            break
                    if end_idx != -1:
                        i = end_idx + 1
                        removed += 1
                        continue
                lines_out.append(lines_in[i])
                i += 1
            if removed:
                with open(ams_path, "w", encoding="utf-8", errors="ignore", newline="") as fh:
                    fh.write("\n".join(lines_out))
                print(f"[OK] miui-services: removed {removed} DrmBroadcast block(s)")
            else:
                print("[SKIP] miui-services: no DrmBroadcast block found")
        except Exception as exc:
            print(f"[ERROR] miui-services: failed to remove DrmBroadcast: {exc}")

    print(f"\n[OK] Done. Files: {total_files}, IS_INTERNATIONAL_BUILD refs: {total_lines}")



def fix_notification(work_dir, settings=None):
    """Legacy variant: patch 3 smali files + PolicyManager.smali."""
    import re as _re

    base_dir = os.path.join(
        work_dir, "Source", "miui_services_unpacked", "smali_classes",
        "com", "android", "server", "am",
    )
    if not os.path.isdir(base_dir):
        print(f"[fix_notification] Directory not found: {base_dir}")
        return

    target_files = [
        "BroadcastQueueModernStubImpl.smali",
        "ProcessManagerService.smali",
        "ProcessSceneCleaner.smali",
    ]

    pattern = _re.compile(
        r'(\s*)sget-boolean\s+(v[0-3]),\s+Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z'
    )

    total_files = 0
    total_lines = 0

    for filename in target_files:
        file_path = os.path.join(base_dir, filename)
        if not os.path.isfile(file_path):
            print(f"[fix_notification] Not found: {filename}")
            continue
        try:
            with open(file_path, "r", encoding="utf-8") as fh:
                lines = fh.read().split("\n")
            new_lines = []
            modified = False
            fixed_in_file = 0
            i = 0
            while i < len(lines):
                line = lines[i]
                new_lines.append(line)
                m = pattern.search(line)
                if m:
                    indent = m.group(1)
                    reg = m.group(2)
                    if i + 1 < len(lines):
                        nxt = lines[i + 1].strip()
                        if not _re.match(rf'const/4\s+{_re.escape(reg)},\s+0x1', nxt):
                            new_lines.append(f"{indent}const/4 {reg}, 0x1")
                            modified = True
                            fixed_in_file += 1
                            print(f"[fix_notification] {filename}: inserted const/4 {reg}, 0x1 after line {i + 1}")
                    else:
                        new_lines.append(f"{indent}const/4 {reg}, 0x1")
                        modified = True
                        fixed_in_file += 1
                        print(f"[fix_notification] {filename}: inserted const/4 {reg}, 0x1 at end")
                i += 1
            if modified:
                with open(file_path, "w", encoding="utf-8") as fh:
                    fh.write("\n".join(new_lines))
                total_files += 1
                total_lines += fixed_in_file
                print(f"[fix_notification] Patched {filename}: {fixed_in_file} line(s)")
            else:
                print(f"[fix_notification] {filename}: no IS_INTERNATIONAL_BUILD to patch")
        except Exception as exc:
            print(f"[fix_notification] Failed {filename}: {exc}")

    # PolicyManager.smali: force CN_MODEL=false
    policy_manager_path = os.path.join(
        work_dir, "Source", "miui_services_unpacked", "smali_classes",
        "com", "miui", "server", "greeze", "PolicyManager.smali",
    )
    if os.path.isfile(policy_manager_path):
        try:
            with open(policy_manager_path, "r", encoding="utf-8") as fh:
                lines = fh.read().split("\n")
            new_lines = []
            modified = False
            pattern_sput = _re.compile(
                r'(\s*)sput-boolean\s+v0,\s+Lcom/miui/server/greeze/PolicyManager;->CN_MODEL:Z'
            )
            i = 0
            while i < len(lines):
                line = lines[i]
                m = pattern_sput.search(line)
                if m:
                    indent = m.group(1)
                    if i > 0:
                        prev = lines[i - 1].strip()
                        if not _re.match(r'const/4\s+v0,\s+0x0', prev):
                            new_lines.append(f"{indent}const/4 v0, 0x0")
                            modified = True
                            print(f"[fix_notification] PolicyManager: inserted const/4 v0, 0x0 before line {i + 1}")
                    else:
                        new_lines.append(f"{indent}const/4 v0, 0x0")
                        modified = True
                        print(f"[fix_notification] PolicyManager: inserted const/4 v0, 0x0 at start")
                new_lines.append(line)
                i += 1
            if modified:
                with open(policy_manager_path, "w", encoding="utf-8") as fh:
                    fh.write("\n".join(new_lines))
                total_files += 1
                total_lines += 1
                print(f"[fix_notification] Patched PolicyManager.smali (CN_MODEL)")
            else:
                print("[fix_notification] PolicyManager: no CN_MODEL to patch")
        except Exception as exc:
            print(f"[fix_notification] Failed PolicyManager: {exc}")
    else:
        print(f"[fix_notification] PolicyManager.smali not found at {policy_manager_path}")

    print(f"[fix_notification] Done. Files: {total_files}, lines: {total_lines}")


def _handle_enable_floating_window_all_app(work_dir, settings):
    """Enable floating window and split screen for all apps.

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Delegates to :func:`enable_floating_window_all_app` and
    :func:`enable_split_screen_all_app`.
    """
    enable_floating_window_all_app(work_dir, settings)
    enable_split_screen_all_app(work_dir, settings)


def enable_floating_window_all_app(work_dir, settings=None):
    """Replace the bodies of ``getFreeformBlackList`` and
    ``getFreeformBlackListFromCloud`` in ``MiuiMultiWindowAdapter.smali`` so
    that no app is excluded from freeform mode.
    """
    miui_multi_window_path = os.path.join(
        work_dir, "Source", "miui_framework_unpacked", "smali_classes",
        "android", "util", "MiuiMultiWindowAdapter.smali",
    )
    if not os.path.isfile(miui_multi_window_path):
        miui_multi_window_path = _find_smali(
            os.path.join(work_dir, "Source", "miui_framework_unpacked"),
            "MiuiMultiWindowAdapter.smali",
        ) or miui_multi_window_path

    print(f"\n[enable_floating_window_all_app]")

    if not os.path.isfile(miui_multi_window_path):
        print(f"\n[ERROR] File not found: {miui_multi_window_path}")
        return

    try:
        with open(miui_multi_window_path, "r", encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().splitlines(True)
    except Exception as exc:
        print(f"\n[ERROR] Failed to read {miui_multi_window_path}: {exc}")
        return

    new_lines = []
    file_modified = False
    i = 0
    total_lines = len(lines)
    while i < total_lines:
        line = lines[i]

        if '.method public static blacklist getFreeformBlackList()Ljava/util/List;' in line:
            new_lines.append(line)
            new_lines.append('    .registers 1\n')
            new_lines.append('    sget-object v0, Landroid/util/MiuiMultiWindowAdapter;->sEmptyList:Ljava/util/List;\n')
            new_lines.append('    return-object v0\n')
            new_lines.append('    .end method\n')
            j = i + 1
            while j < total_lines and '.end method' not in lines[j]:
                j += 1
            i = j + 1
            file_modified = True
            print("\n[OK] Patched getFreeformBlackList")
            continue

        if '.method public static blacklist getFreeformBlackListFromCloud(Landroid/content/Context;)Ljava/util/List;' in line:
            new_lines.append(line)
            new_lines.append('    .registers 7\n')
            new_lines.append('    .annotation system Ldalvik/annotation/Signature;\n')
            new_lines.append('        value = {\n')
            new_lines.append('            "(",\n')
            new_lines.append('            "Landroid/content/Context;",\n')
            new_lines.append('            ")",\n')
            new_lines.append('            "Ljava/util/List<",\n')
            new_lines.append('            "Ljava/lang/String;",\n')
            new_lines.append('            ">;"\n')
            new_lines.append('        }\n')
            new_lines.append('    .end annotation\n')
            new_lines.append('    const-string v0, "MiuiMultiWindowAdapter"\n')
            new_lines.append('    new-instance v1, Ljava/util/ArrayList;\n')
            new_lines.append('    invoke-direct {v1}, Ljava/util/ArrayList;-><init>()V\n')
            new_lines.append('    return-object v1\n')
            new_lines.append('    .end method\n')
            j = i + 1
            while j < total_lines and '.end method' not in lines[j]:
                j += 1
            i = j + 1
            file_modified = True
            print("\n[OK] Patched getFreeformBlackListFromCloud")
            continue

        new_lines.append(line)
        i += 1

    if file_modified:
        try:
            with open(miui_multi_window_path, "w", encoding="utf-8", errors="ignore") as fh:
                fh.writelines(new_lines)
            print("\n[OK] Saved MiuiMultiWindowAdapter.smali")
        except Exception as exc:
            print(f"\n[ERROR] Failed to write: {exc}")
    else:
        print("\n[ERROR] No methods matched")


def _handle_increase_number_of_floating_windows(work_dir, settings):
    """Raise the cap on simultaneous floating windows.

    Routed by :data:`_framework_handlers`. Delegates to
    :func:`increase_number_of_floating_windows`.
    """
    increase_number_of_floating_windows(work_dir, settings)


def increase_number_of_floating_windows(work_dir, settings=None):
    """Force ``getMaxMiuiFreeFormStackCount`` to return ``0x4`` in
    ``MiuiFreeFormStackDisplayStrategy.smali``.
    """
    target_file = os.path.join(
        work_dir, "Source", "miui_services_unpacked", "smali_classes",
        "com", "android", "server", "wm", "MiuiFreeFormStackDisplayStrategy.smali",
    )
    if not os.path.isfile(target_file):
        target_file = _find_smali(
            os.path.join(work_dir, "Source", "miui_services_unpacked"),
            "MiuiFreeFormStackDisplayStrategy.smali",
        ) or target_file

    print(f"\n[increase_number_of_floating_windows]")

    if not os.path.isfile(target_file):
        print(f"\n[ERROR] File not found: {target_file}")
        return

    try:
        with open(target_file, "r", encoding="utf-8") as fh:
            lines = fh.read().splitlines(True)
    except Exception as exc:
        print(f"\n[ERROR] Failed to read {target_file}: {exc}")
        return

    method_start = -1
    method_end = -1
    method_found = False

    for i, line in enumerate(lines):
        if line.lstrip().startswith('.method') and ' getMaxMiuiFreeFormStackCount(' in line:
            method_start = i
            method_found = True
        elif method_found and '.end method' in line:
            method_end = i
            break

    if not method_found:
        print("\n[ERROR] getMaxMiuiFreeFormStackCount not found")
        return
    if method_end == -1:
        print("\n[ERROR] .end method not found")
        return

    new_body = [
        '    .registers 3\n',
        '\n',
        '    const/4 p0, 0x4\n',
        '\n',
        '    return p0\n',
    ]

    new_lines = lines[:method_start + 1] + new_body + lines[method_end:]

    try:
        with open(target_file, "w", encoding="utf-8") as fh:
            fh.writelines(new_lines)
        print("\n[OK] Patched getMaxMiuiFreeFormStackCount -> 0x4")
    except Exception as exc:
        print(f"\n[ERROR] Failed to write: {exc}")


def _handle_enhanced_keyboard(work_dir, settings):
    """Swap Baidu IME references for Google Keyboard.

    Routed by :data:`_framework_handlers`. Delegates to
    :func:`enhanced_keyboard`.
    """
    enhanced_keyboard(work_dir, settings)


def enhanced_keyboard(work_dir, settings=None):
    """Replace ``com.baidu.input_mi`` with ``com.google.android.inputmethod.latin``
    across miui_services + miui_framework smali files.
    """
    old_string = "com.baidu.input_mi"
    new_string = "com.google.android.inputmethod.latin"

    miui_services_root = os.path.join(work_dir, "Source", "miui_services_unpacked")
    miui_framework_root = os.path.join(work_dir, "Source", "miui_framework_unpacked")

    services_files = [
        "DevicePolicyManagerServiceStubImpl.smali",
        "InputManagerServiceStubImpl.smali",
        "InputMethodManagerServiceImpl.smali",
        "ActivityTaskSupervisorImpl.smali",
        "MiuiSplitInputMethodImpl.smali",
        "CloudDataUpdate.smali",
        "AppBehaviorService.smali",
    ]
    framework_files = [
        "InputMethodServiceInjector.smali",
        "DisplayInfoInjector$2.smali",
        "InputMethodManagerStubImpl.smali",
        "AnrEnhanceImpl.smali",
        "HapticFeedbackUtil.smali",
    ]

    total_files = 0
    total_replacements = 0

    print(f"\n[enhanced_keyboard]")

    for root, filenames in (
        (miui_services_root, services_files),
        (miui_framework_root, framework_files),
    ):
        if not os.path.isdir(root):
            print(f"\n[ERROR] Directory not found: {root}")
            continue
        for filename in filenames:
            file_path = _find_smali(root, filename)
            if not file_path:
                print(f"\n[ERROR] Not found: {filename}")
                continue
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
                    content = fh.read()
                count = content.count(old_string)
                if count > 0:
                    with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
                        fh.write(content.replace(old_string, new_string))
                    total_files += 1
                    total_replacements += count
                    print(f"\n[OK] Patched {filename}: {count} replacement(s)")
                else:
                    print(f"\n[ERROR] {filename}: no '{old_string}' to replace")
            except Exception as exc:
                print(f"\n[ERROR] Failed {filename}: {exc}")

    print(f"\n[OK] Done. Files: {total_files}, replacements: {total_replacements}")


def _handle_dark_app_mode(work_dir, settings):
    """Force ``IS_INTERNATIONAL_BUILD = true`` in ``ForceDarkAppListManager.smali``.

    Routed by :data:`_framework_handlers`. Delegates to :func:`dark_app_mode`
    (alias of ``DarkAppList`` from UsagiBuildRom).
    """
    dark_app_mode(work_dir, settings)


def dark_app_mode(work_dir, settings=None):
    """Insert ``const/4 vX, 0x1`` after every
    ``sget-boolean vX, Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z`` line in
    ``ForceDarkAppListManager.smali`` to enable the global dark-app list.
    """
    import re as _re

    print(f"\n[dark_app_mode]")

    miui_services_root = os.path.join(work_dir, "Source", "miui_services_unpacked")
    if not os.path.isdir(miui_services_root):
        print(f"\n[ERROR] Directory not found: {miui_services_root}")
        return

    file_path = _find_smali(miui_services_root, "ForceDarkAppListManager.smali")
    if file_path is None:
        print(f"\n[ERROR] ForceDarkAppListManager.smali not found in {miui_services_root}")
        return

    sget_pattern = _re.compile(
        r'(\s*)sget-boolean\s+(v[1-9]),\s+Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z'
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().split("\n")
    except Exception as exc:
        print(f"\n[ERROR] Failed to read: {exc}")
        return

    new_lines = []
    modified = False
    total_lines_fixed = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        new_lines.append(line)
        m = sget_pattern.search(line)
        if m:
            indent = m.group(1)
            reg = m.group(2)
            if i + 1 < len(lines):
                nxt = lines[i + 1].strip()
                if not nxt.startswith(f'const/4 {reg}, 0x1'):
                    new_lines.append(f"{indent}const/4 {reg}, 0x1")
                    modified = True
                    total_lines_fixed += 1
                    print(f"\n[OK] {os.path.basename(file_path)}: inserted const/4 {reg}, 0x1 after line {i + 1}")
            else:
                new_lines.append(f"{indent}const/4 {reg}, 0x1")
                modified = True
                total_lines_fixed += 1
                print(f"\n[OK] {os.path.basename(file_path)}: inserted const/4 {reg}, 0x1 at end")
        i += 1

    if modified:
        try:
            with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
                fh.write("\n".join(new_lines))
            print(f"\n[OK] Saved {os.path.basename(file_path)} ({total_lines_fixed} lines)")
        except Exception as exc:
            print(f"\n[ERROR] Failed to write: {exc}")
    else:
        print(f"\n[ERROR] {os.path.basename(file_path)}: no IS_INTERNATIONAL_BUILD to patch")


def _handle_enable_cts(work_dir, settings):
    """Patch ``PowerKeyRule.smali`` in ``miui_services_unpacked`` so that the
    power button exposes two extra behaviours:

      * a **double-tap** (``triggerDoubleClick()Z``) launches the Gemini
        overlay whenever the ``hyperur_gemini`` system setting is non-zero
        (see :func:`enable_cts`);
      * a **long press** (``onMiuiLongPress(J)V``) launches the same
        overlay whenever the ``hyperur_cts`` system setting is non-zero
        (see :func:`enable_gemini`).

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Delegates to :func:`enable_cts` and :func:`enable_gemini`.
    """
    enable_cts(work_dir, settings)
    enable_gemini(work_dir, settings)


def enable_cts(work_dir=None, settings=None):
    """Splice the Gemini overlay block at the top of
    ``PowerKeyRule.triggerDoubleClick()Z`` inside
    ``<work_dir>/Source/miui_services_unpacked``.

    The injected smali:

      * reads ``Settings.System.getInt(hyperur_gemini)`` (default ``0``);
      * if the value is non-zero, builds a small ``Bundle`` and calls
        ``ISearchManager.launchAssist(myUserId, bundle)`` — the private API
        HyperOS itself uses to start the assistant (Gemini on stock
        HyperOS);
      * returns ``0x1`` so the original double-tap action is swallowed.

    When the setting is zero the new code falls straight through to
    ``:cond_orig`` and the method behaves exactly as it did before.
    """
    import re as _re

    print(f"\n[enable_cts]")

    miui_services_root = os.path.join(work_dir, "Source", "miui_services_unpacked")
    if not os.path.isdir(miui_services_root):
        print(f"\n[ERROR] Directory not found: {miui_services_root}")
        return

    file_path = _find_smali(miui_services_root, "PowerKeyRule.smali")
    if file_path is None:
        print(f"\n[ERROR] PowerKeyRule.smali not found in {miui_services_root}")
        return

    insert_block = (
        "\n"
        "    iget-object v0, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mContentResolver:Landroid/content/ContentResolver;\n"
        "\n"
        "    const-string/jumbo v1, \"hyperur_gemini\"\n"
        "\n"
        "    const/4 v2, 0x0\n"
        "\n"
        "    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I\n"
        "\n"
        "    move-result v0\n"
        "\n"
        "    if-eqz v0, :cond_orig\n"
        "\n"
        "    # === GỌI GEMINI OVERLAY QUA SEARCH_MANAGER ===\n"
        "    :try_start_0\n"
        "    new-instance v0, Landroid/os/Bundle;\n"
        "\n"
        "    invoke-direct {v0}, Landroid/os/Bundle;-><init>()V\n"
        "\n"
        "    const-string v1, \"android.intent.extra.ASSIST_INPUT_DEVICE_ID\"\n"
        "\n"
        "    const/4 v2, -0x1\n"
        "\n"
        "    invoke-virtual {v0, v1, v2}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V\n"
        "\n"
        "    const-string v1, \"search\"\n"
        "\n"
        "    invoke-static {v1}, Landroid/os/ServiceManager;->getService(Ljava/lang/String;)Landroid/os/IBinder;\n"
        "\n"
        "    move-result-object v1\n"
        "\n"
        "    invoke-static {v1}, Landroid/app/ISearchManager$Stub;->asInterface(Landroid/os/IBinder;)Landroid/app/ISearchManager;\n"
        "\n"
        "    move-result-object v1\n"
        "\n"
        "    invoke-static {}, Landroid/os/UserHandle;->myUserId()I\n"
        "\n"
        "    move-result v2\n"
        "\n"
        "    invoke-interface {v1, v2, v0}, Landroid/app/ISearchManager;->launchAssist(ILandroid/os/Bundle;)V\n"
        "    :try_end_1a\n"
        "    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_1a} :catch_1b\n"
        "\n"
        "    goto :goto_1c\n"
        "\n"
        "    :catch_1b\n"
        "    move-exception v0\n"
        "\n"
        "    :goto_1c\n"
        "    const/4 v0, 0x1\n"
        "    return v0\n"
        "\n"
        "    :cond_orig\n"
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Failed to read: {exc}")
        return

    method_pattern = _re.compile(
        r"\.method[^\n()]*\btriggerDoubleClick\(\)Z\b",
        _re.MULTILINE,
    )
    method_match = method_pattern.search(content)
    if method_match is None:
        print(f"\n[ERROR] triggerDoubleClick()Z not found in {os.path.basename(file_path)}")
        return

    after_method = method_match.end()
    registers_pattern = _re.compile(r"^\s*\.registers\s+\d+", _re.MULTILINE)
    registers_match = registers_pattern.search(content, after_method)
    if registers_match is None:
        print(f"\n[ERROR] .registers directive not found in triggerDoubleClick()Z")
        return

    insert_pos = registers_match.end()
    new_content = content[:insert_pos] + insert_block + content[insert_pos:]

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(f"\n[OK] Patched triggerDoubleClick()Z in {os.path.basename(file_path)}")
    except Exception as exc:
        print(f"\n[ERROR] Failed to write: {exc}")


def enable_gemini(work_dir=None, settings=None):
    import re as _re

    print(f"\n[enable_gemini]")

    miui_services_root = os.path.join(work_dir, "Source", "miui_services_unpacked")
    if not os.path.isdir(miui_services_root):
        print(f"\n[ERROR] Directory not found: {miui_services_root}")
        return

    file_path = _find_smali(miui_services_root, "PowerKeyRule.smali")
    if file_path is None:
        print(f"\n[ERROR] PowerKeyRule.smali not found in {miui_services_root}")
        return

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Failed to read: {exc}")
        return

    method_pattern = _re.compile(
        r"\.method[^\n]*\bonMiuiLongPress\((?:Ljava/lang/Object;)?J\)V\b",
        _re.MULTILINE,
    )
    method_match = method_pattern.search(content)
    if method_match is None:
        print(
            f"\n[ERROR] onMiuiLongPress((Ljava/lang/Object;)?J)V not found in "
            f"{os.path.basename(file_path)}"
        )
        return

    is_a17_sig = "onMiuiLongPress(Ljava/lang/Object;J)V" in method_match.group(0)

    end_method_pattern = _re.compile(r"^\s*\.end\s+method\b", _re.MULTILINE)
    end_method_match = end_method_pattern.search(content, method_match.end())
    if end_method_match is None:
        print(f"\n[ERROR] .end method not found for onMiuiLongPress")
        return

    # The function is intentionally NOT idempotent: re-running it overwrites
    # the method with the canonical body below. The previous
    # "skip-if-marker-present" guard had to be removed because the broken
    # mid-state file already contains ``:try_start_f`` and ``hyperur_cts``
    # markers (just duplicated), so a marker-based skip would leave the
    # broken file untouched. The whole-method rewrite restores the file to
    # the canonical shape on every run.

    if is_a17_sig:
        replacement = (
            ".method protected onMiuiLongPress(Ljava/lang/Object;J)V\n"
            "    .registers 8\n"
            "    .param p1, \"singleKeyGestureEvent\"    # Ljava/lang/Object;\n"
            "    .param p2, \"eventTime\"    # J\n"
            "\n"
            "    iget-boolean v0, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mIsKeyDown:Z\n"
            "\n"
            "    if-nez v0, :cond_down\n"
            "\n"
            "    return-void\n"
            "\n"
            "    :cond_down\n"
            "    const/4 v0, 0x0\n"
            "\n"
            "    .local v0, \"triggered\":Z\n"
            "    invoke-direct {p0}, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->supportMiuiLongPress()Z\n"
            "\n"
            "    move-result v1\n"
            "\n"
            "    if-eqz v1, :cond_30\n"
            "\n"
            "    iget-object v1, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mContentResolver:Landroid/content/ContentResolver;\n"
            "\n"
            "    const-string/jumbo v2, \"hyperur_cts\"\n"
            "\n"
            "    const/4 v3, 0x0\n"
            "\n"
            "    invoke-static {v1, v2, v3}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I\n"
            "\n"
            "    move-result v1\n"
            "\n"
            "    if-eqz v1, :cond_30\n"
            "\n"
            "    iget-object v1, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mWindowManagerPolicy:Lcom/android/server/policy/WindowManagerPolicy;\n"
            "\n"
            "    check-cast v1, Lcom/android/server/policy/BaseMiuiPhoneWindowManager;\n"
            "\n"
            "    const/4 v2, 0x1\n"
            "\n"
            "    invoke-virtual {v1, v2}, Lcom/android/server/policy/BaseMiuiPhoneWindowManager;->setPowerKeyHandled(Z)V\n"
            "\n"
            "    :try_start_f\n"
            "    new-instance v1, Landroid/os/Bundle;\n"
            "\n"
            "    invoke-direct {v1}, Landroid/os/Bundle;-><init>()V\n"
            "\n"
            "    const-string/jumbo v2, \"omni.entry_point\"\n"
            "\n"
            "    const/4 v3, 0x1\n"
            "\n"
            "    invoke-virtual {v1, v2, v3}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V\n"
            "\n"
            "    const-string/jumbo v2, \"search\"\n"
            "\n"
            "    invoke-static {v2}, Landroid/os/ServiceManager;->getService(Ljava/lang/String;)Landroid/os/IBinder;\n"
            "\n"
            "    move-result-object v2\n"
            "\n"
            "    invoke-static {v2}, Landroid/app/ISearchManager$Stub;->asInterface(Landroid/os/IBinder;)Landroid/app/ISearchManager;\n"
            "\n"
            "    move-result-object v2\n"
            "\n"
            "    invoke-static {}, Landroid/os/UserHandle;->myUserId()I\n"
            "\n"
            "    move-result v3\n"
            "\n"
            "    invoke-interface {v2, v3, v1}, Landroid/app/ISearchManager;->launchAssist(ILandroid/os/Bundle;)V\n"
            "    :try_end_2d\n"
            "    .catch Ljava/lang/Exception; {:try_start_f .. :try_end_2d} :catch_2e\n"
            "\n"
            "    goto :goto_2f\n"
            "\n"
            "    :catch_2e\n"
            "    move-exception v1\n"
            "\n"
            "    :goto_2f\n"
            "    const/4 v0, 0x1\n"
            "\n"
            "    :cond_30\n"
            "    if-nez v0, :cond_37\n"
            "\n"
            "    iget-object v1, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mOriginalPowerKeyRuleBridge:Lcom/android/server/policy/OriginalPowerKeyRuleBridge;\n"
            "\n"
            "    invoke-virtual {v1, p1}, Lcom/android/server/policy/OriginalPowerKeyRuleBridge;->onKeyGesture(Ljava/lang/Object;)V\n"
            "\n"
            "    :cond_37\n"
            "    return-void\n"
            ".end method\n"
        )
    else:
        replacement = (
            ".method protected onMiuiLongPress(J)V\n"
            "    .registers 7\n"
            "    .param p1, \"eventTime\"    # J\n"
            "\n"
            "    .line 121\n"
            "    const/4 v0, 0x0\n"
            "\n"
            "    .line 122\n"
            "    .local v0, \"triggered\":Z\n"
            "    invoke-direct {p0}, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->supportMiuiLongPress()Z\n"
            "\n"
            "    move-result v1\n"
            "\n"
            "    if-eqz v1, :cond_30\n"
            "\n"
            "    iget-object v1, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mContentResolver:Landroid/content/ContentResolver;\n"
            "\n"
            "    const-string/jumbo v2, \"hyperur_cts\"\n"
            "\n"
            "    const/4 v3, 0x0\n"
            "\n"
            "    invoke-static {v1, v2, v3}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I\n"
            "\n"
            "    move-result v1\n"
            "\n"
            "    if-eqz v1, :cond_30\n"
            "\n"
            "    iget-object v1, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mWindowManagerPolicy:Lcom/android/server/policy/WindowManagerPolicy;\n"
            "\n"
            "    check-cast v1, Lcom/android/server/policy/BaseMiuiPhoneWindowManager;\n"
            "\n"
            "    const/4 v2, 0x1\n"
            "\n"
            "    invoke-virtual {v1, v2}, Lcom/android/server/policy/BaseMiuiPhoneWindowManager;->setPowerKeyHandled(Z)V\n"
            "\n"
            "    :try_start_f\n"
            "    new-instance v1, Landroid/os/Bundle;\n"
            "\n"
            "    invoke-direct {v1}, Landroid/os/Bundle;-><init>()V\n"
            "\n"
            "    const-string/jumbo v2, \"omni.entry_point\"\n"
            "\n"
            "    const/4 v3, 0x1\n"
            "\n"
            "    invoke-virtual {v1, v2, v3}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V\n"
            "\n"
            "    const-string/jumbo v2, \"search\"\n"
            "\n"
            "    invoke-static {v2}, Landroid/os/ServiceManager;->getService(Ljava/lang/String;)Landroid/os/IBinder;\n"
            "\n"
            "    move-result-object v2\n"
            "\n"
            "    invoke-static {v2}, Landroid/app/ISearchManager$Stub;->asInterface(Landroid/os/IBinder;)Landroid/app/ISearchManager;\n"
            "\n"
            "    move-result-object v2\n"
            "\n"
            "    invoke-static {}, Landroid/os/UserHandle;->myUserId()I\n"
            "\n"
            "    move-result v3\n"
            "\n"
            "    invoke-interface {v2, v3, v1}, Landroid/app/ISearchManager;->launchAssist(ILandroid/os/Bundle;)V\n"
            "    :try_end_2d\n"
            "    .catch Ljava/lang/Exception; {:try_start_f .. :try_end_2d} :catch_2e\n"
            "\n"
            "    goto :goto_2f\n"
            "\n"
            "    :catch_2e\n"
            "    move-exception v1\n"
            "\n"
            "    :goto_2f\n"
            "    const/4 v0, 0x1\n"
            "\n"
            "    .line 127\n"
            "    :cond_30\n"
            "    if-nez v0, :cond_37\n"
            "\n"
            "    .line 128\n"
            "    iget-object v1, p0, Lcom/android/server/input/shortcut/singlekeyrule/PowerKeyRule;->mOriginalPowerKeyRuleBridge:Lcom/android/server/policy/OriginalPowerKeyRuleBridge;\n"
            "\n"
            "    invoke-virtual {v1, p1, p2}, Lcom/android/server/policy/OriginalPowerKeyRuleBridge;->onLongPress(J)V\n"
            "\n"
            "    .line 131\n"
            "    :cond_37\n"
            "    return-void\n"
            ".end method\n"
        )

    new_content = (
        content[:method_match.start()]
        + replacement
        + content[end_method_match.end():]
    )

    sig_label = "onMiuiLongPress(Ljava/lang/Object;J)V" if is_a17_sig else "onMiuiLongPress(J)V"
    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(
            f"\n[OK] Rewrote {sig_label} in "
            f"{os.path.basename(file_path)}"
        )
    except Exception as exc:
        print(f"\n[ERROR] Failed to write: {exc}")


def _handle_disable_thermal_brightness(work_dir, settings):
    """Disable thermal brightness dimming dynamically via ``Settings.System``
    key ``disable_thermal_brightness`` in ``ThermalBrightnessController.smali``.

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Delegates to :func:`disable_thermal_brightness`.
    """
    disable_thermal_brightness(work_dir, settings)


def disable_thermal_brightness(work_dir=None, settings=None):
    """Patch ``ThermalBrightnessController.updateThermalBrightnessIfNeeded()Z``
    inside ``<work_dir>/Source/miui_services_unpacked`` so that when
    ``Settings.System.getInt(cr, "disable_thermal_brightness", 0) != 0``,
    ``mCurrentMaxThermalBrightness`` is forced to ``Float.NaN`` (unrestricted)
    and all thermal brightness limits are bypassed at runtime.
    """
    import re as _re

    print(f"\n[disable_thermal_brightness]")

    miui_services_root = os.path.join(work_dir, "Source", "miui_services_unpacked")
    if not os.path.isdir(miui_services_root):
        print(f"\n[ERROR] Directory not found: {miui_services_root}")
        return

    file_path = _find_smali(miui_services_root, "ThermalBrightnessController.smali")
    if file_path is None:
        print(f"\n[ERROR] ThermalBrightnessController.smali not found in {miui_services_root}")
        return

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Failed to read {file_path}: {exc}")
        return

    method_pattern = _re.compile(
        r"(\.method\s+private\s+updateThermalBrightnessIfNeeded\(\)Z\r?\n)([\s\S]*?)(\.end method)",
        _re.MULTILINE,
    )
    method_match = method_pattern.search(content)
    if method_match is None:
        print(f"\n[ERROR] updateThermalBrightnessIfNeeded()Z not found in {os.path.basename(file_path)}")
        return

    method_body = method_match.group(2)
    if '"disable_thermal_brightness"' in method_body:
        print(f"\n[OK] updateThermalBrightnessIfNeeded()Z đã được patch trước đó, bỏ qua.")
        return

    dir_match = _re.search(r"^([ \t]*\.(registers|locals)[ \t]+)(\d+)", method_body, _re.MULTILINE)
    if dir_match is None:
        print(f"\n[ERROR] .registers/.locals directive not found in updateThermalBrightnessIfNeeded()Z")
        return

    dir_kind = dir_match.group(2)
    cur_count = int(dir_match.group(3))
    min_count = 5 if dir_kind == "registers" else 4
    new_count = max(cur_count, min_count)

    insert_block = (
        "\n"
        "    :try_start_dtb\n"
        "    iget-object v0, p0, Lcom/android/server/display/ThermalBrightnessController;->mContext:Landroid/content/Context;\n"
        "\n"
        "    if-eqz v0, :cond_dtb_orig\n"
        "\n"
        "    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;\n"
        "\n"
        "    move-result-object v0\n"
        "\n"
        "    if-eqz v0, :cond_dtb_orig\n"
        "\n"
        "    const-string v1, \"disable_thermal_brightness\"\n"
        "\n"
        "    const/4 v2, 0x0\n"
        "\n"
        "    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I\n"
        "\n"
        "    move-result v0\n"
        "    :try_end_dtb\n"
        "    .catch Ljava/lang/Exception; {:try_start_dtb .. :try_end_dtb} :catch_dtb\n"
        "\n"
        "    if-eqz v0, :cond_dtb_orig\n"
        "\n"
        "    const/high16 v0, 0x7fc00000\n"
        "\n"
        "    iget v1, p0, Lcom/android/server/display/ThermalBrightnessController;->mCurrentMaxThermalBrightness:F\n"
        "\n"
        "    invoke-static {v1}, Ljava/lang/Float;->isNaN(F)Z\n"
        "\n"
        "    move-result v1\n"
        "\n"
        "    if-eqz v1, :cond_dtb_clear\n"
        "\n"
        "    const/4 v0, 0x0\n"
        "\n"
        "    return v0\n"
        "\n"
        "    :cond_dtb_clear\n"
        "    iput v0, p0, Lcom/android/server/display/ThermalBrightnessController;->mCurrentMaxThermalBrightness:F\n"
        "\n"
        "    const/4 v0, 0x1\n"
        "\n"
        "    return v0\n"
        "\n"
        "    :catch_dtb\n"
        "    move-exception v0\n"
        "\n"
        "    :cond_dtb_orig\n"
    )

    updated_body = (
        method_body[:dir_match.start(3)]
        + str(new_count)
        + insert_block
        + method_body[dir_match.end():]
    )
    new_content = (
        content[:method_match.start(2)]
        + updated_body
        + content[method_match.end(2):]
    )

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(f"\n[OK] Patched updateThermalBrightnessIfNeeded()Z in {os.path.basename(file_path)}")
    except Exception as exc:
        print(f"\n[ERROR] Failed to write {file_path}: {exc}")


def enable_split_screen_all_app(work_dir=None, settings=None):
    """Patch ``MiuiSplitScreenImpl.inResizeBlackList(Ljava/lang/String;)Z`` and
    ``Task.supportsMultiWindowInDisplayAreaForSplit(Lcom/android/server/wm/TaskDisplayArea;)Z``
    so all apps can enter split-screen mode regardless of manifest or blacklist.
    """
    import re as _re

    print(f"\n[enable_split_screen_all_app]")

    # 1. MiuiSplitScreenImpl.smali in miui_services_unpacked
    miui_services_root = os.path.join(work_dir, "Source", "miui_services_unpacked")
    if not os.path.isdir(miui_services_root):
        print(f"\n[ERROR] Directory not found: {miui_services_root}")
    else:
        msi_path = _find_smali(miui_services_root, "MiuiSplitScreenImpl.smali")
        if msi_path is None:
            print(f"\n[ERROR] MiuiSplitScreenImpl.smali not found in {miui_services_root}")
        else:
            try:
                with open(msi_path, "r", encoding="utf-8", errors="ignore") as fh:
                    msi_content = fh.read()
                msi_pattern = _re.compile(
                    r"\.method\s+public\s+inResizeBlackList\(Ljava/lang/String;\)Z[\s\S]*?\.end method",
                    _re.MULTILINE,
                )
                msi_match = msi_pattern.search(msi_content)
                if msi_match is None:
                    print(f"\n[ERROR] inResizeBlackList(Ljava/lang/String;)Z not found in {os.path.basename(msi_path)}")
                else:
                    existing = msi_match.group(0)
                    if (
                        "mResizeBlackList" not in existing
                        and "const/4 v0, 0x0" in existing
                        and "return v0" in existing
                    ):
                        print(f"\n[OK] inResizeBlackList(Ljava/lang/String;)Z đã được patch trước đó, bỏ qua.")
                    else:
                        replacement_msi = (
                            ".method public inResizeBlackList(Ljava/lang/String;)Z\n"
                            "    .registers 3\n"
                            "    .param p1, \"packageName\"    # Ljava/lang/String;\n"
                            "\n"
                            "    const/4 v0, 0x0\n"
                            "\n"
                            "    return v0\n"
                            ".end method"
                        )
                        new_msi = msi_content[:msi_match.start()] + replacement_msi + msi_content[msi_match.end():]
                        with open(msi_path, "w", encoding="utf-8", errors="ignore") as fh:
                            fh.write(new_msi)
                        print(f"\n[OK] Patched inResizeBlackList(Ljava/lang/String;)Z in {os.path.basename(msi_path)}")
            except Exception as exc:
                print(f"\n[ERROR] Failed to patch MiuiSplitScreenImpl.smali: {exc}")

    # 2. Task.smali in services_unpacked
    services_root = os.path.join(work_dir, "Source", "services_unpacked")
    if not os.path.isdir(services_root):
        print(f"\n[ERROR] Directory not found: {services_root}")
    else:
        task_path = _find_smali(services_root, "Task.smali")
        if task_path is None:
            print(f"\n[ERROR] Task.smali not found in {services_root}")
        else:
            try:
                with open(task_path, "r", encoding="utf-8", errors="ignore") as fh:
                    task_content = fh.read()
                task_pattern = _re.compile(
                    r"\.method[^\n]*\bsupportsMultiWindowInDisplayAreaForSplit\(Lcom/android/server/wm/TaskDisplayArea;\)Z[\s\S]*?\.end method",
                    _re.MULTILINE,
                )
                task_match = task_pattern.search(task_content)
                if task_match is None:
                    print(f"\n[ERROR] supportsMultiWindowInDisplayAreaForSplit not found in {os.path.basename(task_path)}")
                else:
                    if ":cond_allow_split" in task_match.group(0):
                        print(f"\n[OK] supportsMultiWindowInDisplayAreaForSplit đã được patch trước đó, bỏ qua.")
                    else:
                        replacement_task = (
                            ".method supportsMultiWindowInDisplayAreaForSplit(Lcom/android/server/wm/TaskDisplayArea;)Z\n"
                            "    .registers 4\n"
                            "    .param p1, \"tda\"    # Lcom/android/server/wm/TaskDisplayArea;\n"
                            "\n"
                            "    iget-object v0, p0, Lcom/android/server/wm/Task;->mAtmService:Lcom/android/server/wm/ActivityTaskManagerService;\n"
                            "\n"
                            "    iget-boolean v0, v0, Lcom/android/server/wm/ActivityTaskManagerService;->mSupportsMultiWindow:Z\n"
                            "\n"
                            "    const/4 v1, 0x0\n"
                            "\n"
                            "    if-nez v0, :cond_allow_tda\n"
                            "\n"
                            "    return v1\n"
                            "\n"
                            "    :cond_allow_tda\n"
                            "    if-nez p1, :cond_allow_split\n"
                            "\n"
                            "    return v1\n"
                            "\n"
                            "    :cond_allow_split\n"
                            "    const/4 v0, 0x1\n"
                            "\n"
                            "    return v0\n"
                            ".end method"
                        )
                        new_task = task_content[:task_match.start()] + replacement_task + task_content[task_match.end():]
                        with open(task_path, "w", encoding="utf-8", errors="ignore") as fh:
                            fh.write(new_task)
                        print(f"\n[OK] Patched supportsMultiWindowInDisplayAreaForSplit in {os.path.basename(task_path)}")
            except Exception as exc:
                print(f"\n[ERROR] Failed to patch Task.smali: {exc}")


def _handle_allow_apk_downgrade(work_dir, settings):
    """Allow installing older APK versions over newer ones by stubbing all
    ``checkDowngrade(...)V`` overloads in ``PackageManagerServiceUtils.smali``.

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Delegates to :func:`allow_apk_downgrade`.
    """
    allow_apk_downgrade(work_dir, settings)


def allow_apk_downgrade(work_dir=None, settings=None):
    """Replace all ``checkDowngrade(...)V`` method bodies in
    ``PackageManagerServiceUtils.smali`` inside ``<work_dir>/Source/services_unpacked``
    with ``return-void`` (keeping ``isDowngradePermitted`` intact for APEX safety).
    """
    import re as _re

    print(f"\n[allow_apk_downgrade]")

    services_root = os.path.join(work_dir, "Source", "services_unpacked")
    if not os.path.isdir(services_root):
        print(f"\n[ERROR] Directory not found: {services_root}")
        return

    file_path = _find_smali(services_root, "PackageManagerServiceUtils.smali")
    if file_path is None:
        print(f"\n[ERROR] PackageManagerServiceUtils.smali not found in {services_root}")
        return

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Failed to read {file_path}: {exc}")
        return

    method_pattern = _re.compile(
        r"(\.method[^\n]*\bcheckDowngrade\([^\n]*\)V[ \t]*\r?\n)(.*?)(\.end method)",
        _re.DOTALL,
    )
    matched_count = 0
    patched_count = 0

    def _is_already_stubbed(body_text):
        meaningful = []
        for raw_line in body_text.splitlines():
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            meaningful.append(stripped)
        if len(meaningful) != 2:
            return False
        first, second = meaningful[0], meaningful[1]
        return (first == ".locals 0" or first.startswith(".registers ")) and second == "return-void"

    def _repl(match):
        nonlocal matched_count, patched_count
        matched_count += 1
        header, body, footer = match.group(1), match.group(2), match.group(3)
        if _is_already_stubbed(body):
            return match.group(0)
        patched_count += 1
        return header + "    .locals 0\n\n    return-void\n" + footer

    new_content = method_pattern.sub(_repl, content)

    if matched_count == 0:
        print(f"\n[ERROR] No checkDowngrade(...)V method found in {os.path.basename(file_path)}")
        return

    if patched_count == 0:
        print(f"\n[OK] checkDowngrade đã được patch trước đó, bỏ qua ({matched_count} method).")
        return

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(f"\n[OK] Patched {patched_count} checkDowngrade(...)V method(s) in {os.path.basename(file_path)}")
    except Exception as exc:
        print(f"\n[ERROR] Failed to write {file_path}: {exc}")


def _handle_wukong_toolbox(work_dir, settings):
    """Wukong Toolbox — install the bundled wukong hook class tree into the
    framework dex and patch the related framework entry points.

    Routed by :data:`_framework_handlers` after the shared stage+unpack
    warm-up. Branches on the Android release reported by ``build.prop``:

      * Android >= 16 -> ``wukong_toolbox`` (ported from UsagiBuildRom:
        copy wukong_toolbox/* into ``framework_unpacked``, apply A15/A16
        bridge fixes, patch ApplicationPackageManager, Instrumentation,
        KeyStore2, AndroidKeyStore helpers, ContentProvider$Transport, plus
        HMA hooks in ``services_unpacked``).
      * Android 14-15 -> ``wukong_toolbox_a15`` (install bridge smali into
        ``framework_unpacked`` and patch KeyStoreSecurityLevel, KeyStore2,
        Instrumentation, ApplicationPackageManager, ContentProvider$Transport,
        plus HMA hooks in ``services_unpacked``).
      * older         -> skipped.
    """
    release = get_android_release(work_dir)
    major, _minor = _android_version_tuple(release)
    if major in (16, 17):
        try:
            wukong_toolbox(work_dir, settings)
        except Exception as exc:
            print(f'[auto_pack_framework] wukong_toolbox failed: {exc}')
    elif major in (14, 15):
        try:
            wukong_toolbox_a15(work_dir, settings)
        except Exception as exc:
            print(f'[auto_pack_framework] wukong_toolbox_a15 failed: {exc}')
    else:
        print(f'[auto_pack_framework] toolbox only supports Android 14-17 '
              f'(detected release="{release}"); skipping')
        return


def wukong_toolbox(work_dir, settings=None):
    """Copy the bundled ``USAGI/wukong_toolbox`` source tree into the
    framework dex and patch the related framework entry points.

    Ported from UsagiBuildRom. Requires the source tree to live at
    ``<project_root>/USAGI/wukong_toolbox`` (where ``project_root`` is the
    directory three levels above this file).
    """
    import shutil as _shutil

    print(f"\n[wukong_toolbox]")

    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    bundle_root = os.path.join(project_root, "bin", "wukong_toolbox")
    source = os.path.join(bundle_root, "framework")
    if not os.path.isdir(source):
        print(f"\n[ERROR] Source directory not found: {source}")
        return

    framework_base = os.path.join(work_dir, "Source", "framework_unpacked")
    if not os.path.isdir(framework_base):
        print(f"\n[ERROR] framework_unpacked not found: {framework_base}")
        return
    services_base = os.path.join(work_dir, "Source", "services_unpacked")

    smali_classes6 = os.path.join(framework_base, "smali_classes6")
    if os.path.isdir(smali_classes6):
        target_base = smali_classes6
        print("\n[OK] Target dex: smali_classes6")
    else:
        target_base = os.path.join(framework_base, "smali_classes5")
        os.makedirs(target_base, exist_ok=True)
        print("\n[OK] Target dex: smali_classes5")

    try:
        for entry in os.listdir(source):
            dest = os.path.join(target_base, entry)
            src_path = os.path.join(source, entry)
            if os.path.isdir(src_path):
                if os.path.isdir(dest):
                    for dirpath, _dirnames, filenames in os.walk(src_path):
                        rel = os.path.relpath(dirpath, src_path)
                        out_dir = os.path.join(dest, rel) if rel != "." else dest
                        os.makedirs(out_dir, exist_ok=True)
                        for fn in filenames:
                            _shutil.copy2(os.path.join(dirpath, fn), os.path.join(out_dir, fn))
                else:
                    _shutil.copytree(src_path, dest)
            else:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                _shutil.copy2(src_path, dest)
        file_count = sum(1 for _dirpath, _dirs, files in os.walk(source) for _ in files)
        print(f"\n[OK] Copied {file_count} file(s) into {os.path.basename(target_base)}")
    except Exception as exc:
        print(f"\n[ERROR] Copy failed: {exc}")
        return

    bridge_patches = [
        ("UrHmaPolicyBridge.smali", _patch_wukong_hma_bridge_a15),
        ("UrInstrumentationHook.smali", _patch_wukong_instrumentation_hook_a15),
    ]
    for filename, patcher in bridge_patches:
        file_path = _find_smali(target_base, filename)
        if not file_path:
            print(f"\n[ERROR] Bridge file not found in {os.path.basename(target_base)}: {filename}")
            continue
        try:
            if patcher(file_path):
                print(f"\n[OK] Patched bridge {filename}")
            else:
                print(f"\n[INFO] Bridge {filename} already patched or skipped")
        except Exception as exc:
            print(f"\n[ERROR] Bridge {filename} failed: {exc}")

    patch_targets = [
        ("ApplicationPackageManager.smali", _patch_application_package_manager_wukong),
        ("Instrumentation.smali", _patch_instrumentation_wukong),
        ("KeyStore2.smali", _patch_keystore2_wukong),
        ("AndroidKeyStoreKeyPairGeneratorSpi.smali", _patch_androidkeystore_keypair_generator_wukong),
        ("AndroidKeyStorePublicKey.smali", _patch_androidkeystore_publickey_wukong),
        ("AndroidKeyStoreSpi.smali", _patch_androidkeystore_spi_wukong),
        ("ContentProvider$Transport.smali", _patch_content_provider_transport_wukong_a15),
    ]
    for filename, patcher in patch_targets:
        file_path = _find_smali(framework_base, filename)
        if not file_path:
            print(f"\n[ERROR] Not found: {filename}")
            continue
        try:
            if patcher(file_path):
                print(f"\n[OK] Patched {filename}")
            else:
                print(f"\n[ERROR] {filename}: nothing to patch")
        except Exception as exc:
            print(f"\n[ERROR] {filename} failed: {exc}")

    # Android 17 (API 37) ART blocks Field.set() on static final fields for targetSdk 37 apps
    # (e.g. Google Photos), throwing IllegalAccessException in UrInstrumentationHook.setPropValue().
    # Removing ACC_FINAL from spoofed Build / Build$VERSION fields restores runtime spoofing cleanly.
    build_mutable_targets = [
        (
            "android/os/Build.smali",
            ("BRAND", "MANUFACTURER", "DEVICE", "PRODUCT", "MODEL", "FINGERPRINT", "ID", "TAGS", "TYPE"),
        ),
        (
            "android/os/Build$VERSION.smali",
            ("SECURITY_PATCH",),
        ),
    ]
    for rel_path, field_names in build_mutable_targets:
        file_path = _find_smali_relpath(framework_base, rel_path)
        if not file_path:
            print(f"\n[ERROR] Not found: {rel_path}")
            continue
        try:
            if _patch_build_mutable_spoof_fields_wukong(file_path, field_names):
                print(f"\n[OK] Patched mutable spoof fields in {rel_path}")
            else:
                print(f"\n[INFO] {rel_path}: spoof fields already mutable or skipped")
        except Exception as exc:
            print(f"\n[ERROR] {rel_path} failed: {exc}")

    if not os.path.isdir(services_base):
        print(f"\n[ERROR] services_unpacked not found: {services_base}")
    else:
        services_targets = [
            ("PackageManagerService.smali", _patch_pms_wukong_a15),
            ("AppsFilterBase.smali", _patch_apps_filter_base_wukong_a15),
            ("ComputerEngine.smali", _patch_computer_engine_wukong_a15),
            ("AccessibilityManagerService.smali", _patch_accessibility_manager_service_wukong_a15),
        ]
        for filename, patcher in services_targets:
            file_path = _find_smali(services_base, filename)
            if not file_path:
                print(f"\n[ERROR] Not found in services_unpacked: {filename}")
                continue
            try:
                if patcher(file_path):
                    print(f"\n[OK] Patched {filename}")
                else:
                    print(f"\n[ERROR] {filename}: nothing to patch")
            except Exception as exc:
                print(f"\n[ERROR] {filename} failed: {exc}")

    system_ext_source = os.path.join(bundle_root, "system_ext")
    system_ext_dest = _resolve_system_ext_dest(work_dir)
    if not os.path.isdir(system_ext_source):
        print(f"\n[INFO] system_ext source not found, skipping: {system_ext_source}")
        return
    try:
        os.makedirs(system_ext_dest, exist_ok=True)
        _shutil.copytree(system_ext_source, system_ext_dest, dirs_exist_ok=True)
        file_count = sum(1 for _dp, _dn, files in os.walk(system_ext_source) for _ in files)
        print(f"\n[OK] Merged {file_count} file(s) from system_ext into {system_ext_dest}")
    except Exception as exc:
        print(f"\n[ERROR] system_ext merge failed: {exc}")


def _find_smali_relpath(root_dir, rel_path):
    """Locate ``rel_path`` (e.g. ``android/os/Build.smali``) across ``smali_classes*`` subtrees."""
    if not root_dir or not rel_path or not os.path.isdir(root_dir):
        return None
    parts = [p for p in rel_path.replace("\\", "/").split("/") if p]
    direct = os.path.join(root_dir, *parts)
    if os.path.isfile(direct):
        return direct
    for entry in sorted(os.listdir(root_dir)):
        sub = os.path.join(root_dir, entry)
        if os.path.isdir(sub):
            cand = os.path.join(sub, *parts)
            if os.path.isfile(cand):
                return cand
    return None


def _patch_build_mutable_spoof_fields_wukong(file_path, field_names):
    """Strip ``final`` from spoofed ``Build`` / ``Build$VERSION`` static String fields.

    Android 17 (API 37) ART rejects ``Field.set()`` on ``static final`` fields with
    ``IllegalAccessException`` for apps targeting API 37+. These fields are initialized
    dynamically in ``<clinit>`` (not compile-time constants), so stripping ``final`` is
    binary-compatible and allows ``UrInstrumentationHook.setPropValue()`` to work on A17+.
    """
    import re as _re

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            lines = fh.readlines()
    except Exception as exc:
        print(f"\n[ERROR] Read failed for {file_path}: {exc}")
        return False

    name_alt = "|".join(_re.escape(n) for n in field_names)
    pattern = _re.compile(
        rf"^(\.field\s+(?:public|protected|private)\s+static)\s+final\b(.*\b(?:{name_alt}):Ljava/lang/String;)(\r?\n?)$"
    )
    changed = 0
    out_lines = []
    for line in lines:
        new_line, n = pattern.subn(r"\1\2\3", line, count=1)
        if n:
            changed += n
        out_lines.append(new_line)

    if changed:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(out_lines))
        return True
    return False


def _patch_application_package_manager_wukong(file_path):
    """Patch ``hasSystemFeature(String, int)`` in ApplicationPackageManager.smali."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrPackageManagerHook;->maybeOverride" in content:
            print("[ERROR] ApplicationPackageManager.smali already patched")
            return False
        modified = False

        old1 = "invoke-static {p1, p2}, Lcom/android/internal/pm/RoSystemFeatures;->maybeHasFeature(Ljava/lang/String;I)Ljava/lang/Boolean;"
        new1 = "invoke-static {p1, p2}, Lcom/ur/manager/UrPackageManagerHook;->maybeOverride(Ljava/lang/String;I)Ljava/lang/Boolean;"
        if old1 in content:
            content = content.replace(old1, new1, 1)
            modified = True

        old2 = "    iget-boolean v1, p0, Landroid/app/ApplicationPackageManager;->mUseSystemFeaturesCache:Z\n"
        insert_code = (
            "\n    invoke-static {p1, p2}, Lcom/android/internal/pm/RoSystemFeatures;->maybeHasFeature(Ljava/lang/String;I)Ljava/lang/Boolean;\n"
            "\n    move-result-object v0\n"
            "\n    if-eqz v0, :ur_apm\n"
            "\n    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z\n"
            "\n    move-result v1\n"
            "\n    return v1\n"
            "\n    :ur_apm\n\n"
        )
        if old2 in content:
            content = content.replace(old2, insert_code + old2, 1)
            modified = True

        if modified:
            with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
                fh.write(content)
        return modified
    except Exception as exc:
        print(f"\n[ERROR] ApplicationPackageManager failed: {exc}")
        return False


def _patch_instrumentation_wukong(file_path):
    """Patch both ``newApplication`` overloads in Instrumentation.smali."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrInstrumentationHook;->onApplicationAttached" in content:
            print("[ERROR] Instrumentation.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] Instrumentation read failed: {exc}")
        return False

    patched1 = False
    patched2 = False
    new_lines = []
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()

        if (
            stripped.startswith(".method")
            and "static" in stripped
            and "newApplication(Ljava/lang/Class;Landroid/content/Context;)Landroid/app/Application;" in stripped
        ):
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched1 and cur == "invoke-virtual {v0, p1}, Landroid/app/Application;->attach(Landroid/content/Context;)V":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(lines[i])
                    i += 1
                    new_lines.append(f"\n{indent}invoke-static {{p1}}, Lcom/ur/manager/UrInstrumentationHook;->onApplicationAttached(Landroid/content/Context;)V\n")
                    patched1 = True
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        if (
            stripped.startswith(".method")
            and "whitelist" in stripped
            and "newApplication(Ljava/lang/ClassLoader;Ljava/lang/String;Landroid/content/Context;)Landroid/app/Application;" in stripped
        ):
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched2 and cur == "invoke-virtual {v0, p3}, Landroid/app/Application;->attach(Landroid/content/Context;)V":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(lines[i])
                    i += 1
                    new_lines.append(f"\n{indent}invoke-static {{p3}}, Lcom/ur/manager/UrInstrumentationHook;->onApplicationAttached(Landroid/content/Context;)V\n")
                    patched2 = True
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        new_lines.append(lines[i])
        i += 1

    if patched1 or patched2:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched1 or patched2


def _patch_keystore2_wukong(file_path):
    """Patch ``deleteKey`` and ``getKeyEntry`` in KeyStore2.smali."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrFrameworkBridge;->deleteKey" in content:
            print("[ERROR] KeyStore2.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] KeyStore2 read failed: {exc}")
        return False

    patched_delete = False
    patched_get = False
    new_lines = []
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()

        if stripped.startswith(".method") and "public blacklist deleteKey(Landroid/system/keystore2/KeyDescriptor;)V" in stripped:
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched_delete and cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskWrite()V":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(lines[i])
                    i += 1
                    new_lines.append(f"\n{indent}invoke-static {{p1}}, Lcom/ur/manager/UrFrameworkBridge;->deleteKey(Landroid/system/keystore2/KeyDescriptor;)Z\n")
                    new_lines.append(f"\n{indent}move-result v0\n")
                    new_lines.append(f"\n{indent}if-nez v0, :ur_ks2_a\n")
                    patched_delete = True
                    continue
                if patched_delete and cur == "return-void":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"\n{indent}:ur_ks2_a\n")
                    new_lines.append(lines[i])
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        if stripped.startswith(".method") and "public blacklist getKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;" in stripped:
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched_get and cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskRead()V":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(lines[i])
                    i += 1
                    new_lines.append(f"\n{indent}invoke-static {{p1}}, Lcom/ur/manager/UrFrameworkBridge;->preGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;\n")
                    new_lines.append(f"\n{indent}move-result-object v0\n")
                    new_lines.append(f"\n{indent}if-nez v0, :ur_ks2_b\n")
                    patched_get = True
                    continue
                if patched_get and cur == "return-object v0":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}invoke-static {{p1, v0}}, Lcom/ur/manager/UrFrameworkBridge;->postGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;\n")
                    new_lines.append(f"\n{indent}move-result-object v0\n")
                    new_lines.append(f"\n{indent}:ur_ks2_b\n")
                    new_lines.append(lines[i])
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        new_lines.append(lines[i])
        i += 1

    if patched_delete or patched_get:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched_delete or patched_get


def _patch_androidkeystore_keypair_generator_wukong(file_path):
    """Patch ``generateKeyPair`` in AndroidKeyStoreKeyPairGeneratorSpi.smali."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrFrameworkBridge;->maybeGenerateKey" in content:
            print("[ERROR] AndroidKeyStoreKeyPairGeneratorSpi.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] KeyPairGenerator read failed: {exc}")
        return False

    patched = False
    new_lines = []
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()

        if stripped.startswith(".method") and "public whitelist test-api generateKeyPair()Ljava/security/KeyPair;" in stripped:
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched and cur == "invoke-virtual/range {v7 .. v12}, Landroid/security/KeyStoreSecurityLevel;->generateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[B)Landroid/system/keystore2/KeyMetadata;":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"\n")
                    new_lines.append(f"{indent}move v13, v5\n")
                    new_lines.append(f"\n{indent}invoke-static/range {{v8 .. v13}}, Lcom/ur/manager/UrFrameworkBridge;->maybeGenerateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[BI)Landroid/system/keystore2/KeyMetadata;\n")
                    new_lines.append(f"\n{indent}move-result-object v0\n")
                    new_lines.append(f"\n{indent}if-nez v0, :ur_akkg\n")
                    new_lines.append(f"\n")
                    new_lines.append(lines[i])
                    i += 1
                    patched = True
                    continue
                if patched and cur == "move-object v4, v0":
                    new_lines.append(f"{indent}:ur_akkg\n")
                    new_lines.append(f"\n")
                    new_lines.append(lines[i])
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        new_lines.append(lines[i])
        i += 1

    if patched:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched


def _patch_androidkeystore_publickey_wukong(file_path):
    """Patch ``getCertificate`` and ``getCertificateChain`` in AndroidKeyStorePublicKey.smali."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrFrameworkBridge;->maybePatchCertificate" in content:
            print(f"[ERROR] AndroidKeyStorePublicKey.smali already patched")
            return False
    except Exception as exc:
        print(f"\n[ERROR] PublicKey read failed: {exc}")
        return False

    new_cert = """.method public blacklist getCertificate()[B
    .registers 4

    invoke-virtual {p0}, Landroid/security/keystore2/AndroidKeyStoreKey;->getUserKeyDescriptor()Landroid/system/keystore2/KeyDescriptor;

    move-result-object v0

    if-eqz v0, :ur_akpub_c

    iget-object v0, v0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    goto :ur_akpub_g

    :ur_akpub_c
    const/4 v0, 0x0

    :ur_akpub_g
    iget-object v1, p0, Landroid/security/keystore2/AndroidKeyStorePublicKey;->mCertificate:[B

    iget-object v2, p0, Landroid/security/keystore2/AndroidKeyStorePublicKey;->mCertificateChain:[B

    invoke-static {v0, v1, v2}, Lcom/ur/manager/UrFrameworkBridge;->maybePatchCertificate(Ljava/lang/String;[B[B)[B

    move-result-object v0

    return-object v0
.end method"""

    new_chain = """.method public blacklist getCertificateChain()[B
    .registers 4

    invoke-virtual {p0}, Landroid/security/keystore2/AndroidKeyStoreKey;->getUserKeyDescriptor()Landroid/system/keystore2/KeyDescriptor;

    move-result-object v0

    if-eqz v0, :ur_akpub_c

    iget-object v0, v0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    goto :ur_akpub_g

    :ur_akpub_c
    const/4 v0, 0x0

    :ur_akpub_g
    iget-object v1, p0, Landroid/security/keystore2/AndroidKeyStorePublicKey;->mCertificate:[B

    iget-object v2, p0, Landroid/security/keystore2/AndroidKeyStorePublicKey;->mCertificateChain:[B

    invoke-static {v0, v1, v2}, Lcom/ur/manager/UrFrameworkBridge;->maybePatchCertificateChain(Ljava/lang/String;[B[B)[B

    move-result-object v0

    return-object v0
.end method"""

    old_cert = ".method public blacklist getCertificate()[B\n    .registers 2\n\n    .line 52\n    iget-object v0, p0, Landroid/security/keystore2/AndroidKeyStorePublicKey;->mCertificate:[B\n\n    return-object v0\n.end method"
    old_chain = ".method public blacklist getCertificateChain()[B\n    .registers 2\n\n    .line 60\n    iget-object v0, p0, Landroid/security/keystore2/AndroidKeyStorePublicKey;->mCertificateChain:[B\n\n    return-object v0\n.end method"

    patched = False
    if old_cert in content:
        content = content.replace(old_cert, new_cert)
        patched = True
    if old_chain in content:
        content = content.replace(old_chain, new_chain)
        patched = True
    if patched:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(content)
    return patched


def _patch_androidkeystore_spi_wukong(file_path):
    """Patch AndroidKeyStoreSpi.smali for wukong."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrFrameworkBridge;->maybePatchKeyEntryResponse" in content:
            print(f"[ERROR] AndroidKeyStoreSpi.smali already patched")
            return False
        patched = False

        old_getkeyentry = "    invoke-virtual {v1, v0}, Landroid/security/KeyStore2;->getKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;\n\n    move-result-object v1"
        new_getkeyentry = "    invoke-virtual {v1, v0}, Landroid/security/KeyStore2;->getKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;\n\n    move-result-object v1\n\n    invoke-static {p1, v1}, Lcom/ur/manager/UrFrameworkBridge;->maybePatchKeyEntryResponse(Ljava/lang/String;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;\n\n    move-result-object v1\n\n"
        if old_getkeyentry in content:
            content = content.replace(old_getkeyentry, new_getkeyentry)
            patched = True

        old_loadkey = "    invoke-static {v0, p1, v1}, Landroid/security/keystore2/AndroidKeyStoreProvider;->loadAndroidKeyStoreKeyFromKeystore(Landroid/security/KeyStore2;Ljava/lang/String;I)Landroid/security/keystore2/AndroidKeyStoreKey;\n\n    move-result-object v0"
        new_loadkey = "    invoke-static {v0, p1, v1}, Landroid/security/keystore2/AndroidKeyStoreProvider;->loadAndroidKeyStoreKeyFromKeystore(Landroid/security/KeyStore2;Ljava/lang/String;I)Landroid/security/keystore2/AndroidKeyStoreKey;\n\n    move-result-object v0\n\n    invoke-static {p1, v0}, Lcom/ur/manager/UrFrameworkBridge;->maybeSwapLoadedKey(Ljava/lang/String;Ljava/security/Key;)Ljava/security/Key;\n\n    move-result-object v0\n\n"
        if old_loadkey in content:
            content = content.replace(old_loadkey, new_loadkey)
            patched = True

        if patched:
            with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
                fh.write(content)
        return patched
    except Exception as exc:
        print(f"\n[ERROR] KeyStoreSpi failed: {exc}")
        return False

def wukong_toolbox_a15(work_dir, settings=None):
    """Install the Wukong bridge smali classes into ``framework_unpacked`` and
    patch Android 14/15 framework & services entry points (based on ``a15.txt``).
    """
    import shutil as _shutil

    print(f"\n[wukong_toolbox_a15]")

    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    bundle_root = os.path.join(project_root, "bin", "wukong_toolbox")
    source_a15 = os.path.join(bundle_root, "framework_a15")
    source_fallback = os.path.join(bundle_root, "framework")
    source = source_a15 if os.path.isdir(source_a15) else source_fallback
    if not os.path.isdir(source):
        print(f"\n[ERROR] Source directory not found: {source_a15} (fallback: {source_fallback})")
        return

    framework_base = os.path.join(work_dir, "Source", "framework_unpacked")
    if not os.path.isdir(framework_base):
        print(f"\n[ERROR] framework_unpacked not found: {framework_base}")
        return
    services_base = os.path.join(work_dir, "Source", "services_unpacked")

    smali_classes6 = os.path.join(framework_base, "smali_classes6")
    if os.path.isdir(smali_classes6):
        target_base = smali_classes6
        print("\n[OK] Target dex: smali_classes6")
    else:
        target_base = os.path.join(framework_base, "smali_classes5")
        os.makedirs(target_base, exist_ok=True)
        print("\n[OK] Target dex: smali_classes5")

    try:
        for entry in os.listdir(source):
            dest = os.path.join(target_base, entry)
            src_path = os.path.join(source, entry)
            if os.path.isdir(src_path):
                if os.path.isdir(dest):
                    for dirpath, _dirnames, filenames in os.walk(src_path):
                        rel = os.path.relpath(dirpath, src_path)
                        out_dir = os.path.join(dest, rel) if rel != "." else dest
                        os.makedirs(out_dir, exist_ok=True)
                        for fn in filenames:
                            _shutil.copy2(os.path.join(dirpath, fn), os.path.join(out_dir, fn))
                else:
                    _shutil.copytree(src_path, dest)
            else:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                _shutil.copy2(src_path, dest)
        file_count = sum(1 for _dirpath, _dirs, files in os.walk(source) for _ in files)
        print(f"\n[OK] Copied {file_count} file(s) into {os.path.basename(target_base)}")
    except Exception as exc:
        print(f"\n[ERROR] Copy failed: {exc}")
        return

    bridge_patches = [
        ("UrHmaPolicyBridge.smali", _patch_wukong_hma_bridge_a15),
        ("UrInstrumentationHook.smali", _patch_wukong_instrumentation_hook_a15),
    ]
    for filename, patcher in bridge_patches:
        file_path = _find_smali(target_base, filename)
        if not file_path:
            print(f"\n[ERROR] Bridge file not found in {os.path.basename(target_base)}: {filename}")
            continue
        try:
            if patcher(file_path):
                print(f"\n[OK] Patched bridge {filename}")
            else:
                print(f"\n[INFO] Bridge {filename} already patched or skipped")
        except Exception as exc:
            print(f"\n[ERROR] Bridge {filename} failed: {exc}")

    framework_targets = [
        ("KeyStoreSecurityLevel.smali", _patch_keystore_security_level_wukong_a15),
        ("KeyStore2.smali", _patch_keystore2_wukong_a15),
        ("Instrumentation.smali", _patch_instrumentation_wukong),
        ("ApplicationPackageManager.smali", _patch_application_package_manager_wukong_a15),
        ("ContentProvider$Transport.smali", _patch_content_provider_transport_wukong_a15),
    ]
    for filename, patcher in framework_targets:
        file_path = _find_smali(framework_base, filename)
        if not file_path:
            print(f"\n[ERROR] Not found in framework_unpacked: {filename}")
            continue
        try:
            if patcher(file_path):
                print(f"\n[OK] Patched {filename}")
            else:
                print(f"\n[ERROR] {filename}: nothing to patch")
        except Exception as exc:
            print(f"\n[ERROR] {filename} failed: {exc}")

    if not os.path.isdir(services_base):
        print(f"\n[ERROR] services_unpacked not found: {services_base}")
    else:
        services_targets = [
            ("PackageManagerService.smali", _patch_pms_wukong_a15),
            ("AppsFilterBase.smali", _patch_apps_filter_base_wukong_a15),
            ("ComputerEngine.smali", _patch_computer_engine_wukong_a15),
            ("AccessibilityManagerService.smali", _patch_accessibility_manager_service_wukong_a15),
        ]
        for filename, patcher in services_targets:
            file_path = _find_smali(services_base, filename)
            if not file_path:
                print(f"\n[ERROR] Not found in services_unpacked: {filename}")
                continue
            try:
                if patcher(file_path):
                    print(f"\n[OK] Patched {filename}")
                else:
                    print(f"\n[ERROR] {filename}: nothing to patch")
            except Exception as exc:
                print(f"\n[ERROR] {filename} failed: {exc}")

    system_ext_source = os.path.join(bundle_root, "system_ext")
    system_ext_dest = _resolve_system_ext_dest(work_dir)
    if not os.path.isdir(system_ext_source):
        print(f"\n[INFO] system_ext source not found, skipping: {system_ext_source}")
    else:
        try:
            os.makedirs(system_ext_dest, exist_ok=True)
            _shutil.copytree(system_ext_source, system_ext_dest, dirs_exist_ok=True)
            file_count = sum(1 for _dp, _dn, files in os.walk(system_ext_source) for _ in files)
            print(f"\n[OK] Merged {file_count} file(s) from system_ext into {system_ext_dest}")
        except Exception as exc:
            print(f"\n[ERROR] system_ext merge failed: {exc}")


def _patch_wukong_hma_bridge_a15(file_path):
    """Patch ``UrHmaPolicyBridge.registerPolicySyncReceiver`` to pass ``RECEIVER_EXPORTED`` (0x2) on A15."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        sig_5arg = "Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;Ljava/lang/String;Landroid/os/Handler;I)Landroid/content/Intent;"
        if sig_5arg in content:
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] UrHmaPolicyBridge read failed: {exc}")
        return False

    patched_regs = False
    patched_call = False
    new_lines = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped == ".method public static registerPolicySyncReceiver(Landroid/content/Context;)V":
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                m_reg = _re.match(r"^\.registers\s+(\d+)$", cur)
                if not patched_regs and m_reg:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    reg_count = int(m_reg.group(1))
                    if reg_count < 11:
                        new_lines.append(f"{indent}.registers 11\n")
                    else:
                        new_lines.append(lines[i])
                    patched_regs = True
                    i += 1
                    continue
                if not patched_call and cur == "new-instance v0, Landroid/content/IntentFilter;":
                    j = i
                    found_4arg = False
                    while j < len(lines) and not lines[j].strip().startswith(".end method"):
                        if "Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;Ljava/lang/String;Landroid/os/Handler;)Landroid/content/Intent;" in lines[j]:
                            found_4arg = True
                            break
                        j += 1
                    if found_4arg:
                        indent = _re.match(r"^(\s*)", lines[i]).group(1)
                        new_lines.append(f"{indent}new-instance v6, Landroid/content/IntentFilter;\n\n")
                        new_lines.append(f'{indent}const-string v0, "com.ur.manager.action.HMA_POLICY_CHANGED"\n\n')
                        new_lines.append(f"{indent}invoke-direct {{v6, v0}}, Landroid/content/IntentFilter;-><init>(Ljava/lang/String;)V\n\n")
                        new_lines.append(f"{indent}move-object v4, p0\n\n")
                        new_lines.append(f"{indent}sget-object v5, Lcom/ur/manager/UrHmaPolicyBridge;->POLICY_UPDATE_RECEIVER:Landroid/content/BroadcastReceiver;\n\n")
                        new_lines.append(f'{indent}const-string v7, "org.ur.teemanager.permission.ACCESS_CONFIG"\n\n')
                        new_lines.append(f"{indent}const/4 v8, 0x0\n\n")
                        new_lines.append(f"{indent}const/4 v9, 0x2\n\n")
                        new_lines.append(f"{indent}invoke-virtual/range {{v4 .. v9}}, {sig_5arg}\n")
                        patched_call = True
                        i = j + 1
                        continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue
        new_lines.append(lines[i])
        i += 1

    if patched_call:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched_call


def _patch_wukong_instrumentation_hook_a15(file_path):
    """Guard ``UrInstrumentationHook.onApplicationAttached`` against self-invoking on ``com.ur.manager``."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if ":cond_ur_not_self" in content:
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] UrInstrumentationHook read failed: {exc}")
        return False

    patched = False
    new_lines = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped == ".method public static onApplicationAttached(Landroid/content/Context;)V":
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                m_call = _re.match(
                    r"^invoke-static \{(v\d+)\}, Lcom/ur/manager/UrInstrumentationHook;->isDirectTargetPackage\(Ljava/lang/String;\)Z$",
                    cur,
                )
                if not patched and m_call:
                    pkg_reg = m_call.group(1)
                    scratch = None
                    k = i + 1
                    while k < len(lines) and k <= i + 4:
                        m_res = _re.match(r"^move-result (v\d+)$", lines[k].strip())
                        if m_res:
                            scratch = m_res.group(1)
                            break
                        if lines[k].strip():
                            break
                        k += 1
                    if scratch:
                        indent = _re.match(r"^(\s*)", lines[i]).group(1)
                        new_lines.append(f'{indent}const-string {scratch}, "com.ur.manager"\n\n')
                        new_lines.append(f"{indent}invoke-virtual {{{scratch}, {pkg_reg}}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n")
                        new_lines.append(f"{indent}move-result {scratch}\n\n")
                        new_lines.append(f"{indent}if-eqz {scratch}, :cond_ur_not_self\n\n")
                        new_lines.append(f"{indent}return-void\n\n")
                        new_lines.append(f"{indent}:cond_ur_not_self\n")
                        new_lines.append(lines[i])
                        patched = True
                        i += 1
                        continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue
        new_lines.append(lines[i])
        i += 1

    if patched:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched


def _patch_keystore_security_level_wukong_a15(file_path):
    """Patch ``KeyStoreSecurityLevel.smali`` for A15 ``maybeGenerateKey`` hook and ``mSecurityLevelInt``."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrFrameworkBridge;->maybeGenerateKey" in content:
            print("[ERROR] KeyStoreSecurityLevel.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] KeyStoreSecurityLevel read failed: {exc}")
        return False

    patched_field = "mSecurityLevelInt:I" in content
    patched_init = False
    patched_setter = "setSecurityLevelInt(I)V" in content
    patched_gen = False
    new_lines = []
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()

        if not patched_field and stripped == ".field private final blacklist mSecurityLevel:Landroid/system/keystore2/IKeystoreSecurityLevel;":
            new_lines.append(lines[i])
            new_lines.append("\n.field private blacklist mSecurityLevelInt:I\n")
            patched_field = True
            i += 1
            continue

        if stripped.startswith(".method") and "<init>(Landroid/system/keystore2/IKeystoreSecurityLevel;)V" in stripped:
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched_init and cur == "return-void":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}const/4 v0, 0x1\n\n")
                    new_lines.append(f"{indent}iput v0, p0, Landroid/security/KeyStoreSecurityLevel;->mSecurityLevelInt:I\n\n")
                    new_lines.append(lines[i])
                    patched_init = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
                if not patched_setter:
                    new_lines.append(
                        "\n.method blacklist setSecurityLevelInt(I)V\n"
                        "    .registers 2\n"
                        '    .param p1, "securityLevelInt"    # I\n\n'
                        "    iput p1, p0, Landroid/security/KeyStoreSecurityLevel;->mSecurityLevelInt:I\n\n"
                        "    return-void\n"
                        ".end method\n"
                    )
                    patched_setter = True
            continue

        if stripped.startswith(".method") and "generateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[B)Landroid/system/keystore2/KeyMetadata;" in stripped:
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                is_gen_anchor = (
                    cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskWrite()V"
                    or bool(_re.match(r"^new-instance v\d+, Landroid/security/KeyStoreSecurityLevel\$\$ExternalSyntheticLambda", cur))
                )
                if not patched_gen and is_gen_anchor:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}move-object v0, p1\n\n")
                    new_lines.append(f"{indent}move-object v1, p2\n\n")
                    new_lines.append(f"{indent}move-object v2, p3\n\n")
                    new_lines.append(f"{indent}move v3, p4\n\n")
                    new_lines.append(f"{indent}move-object v4, p5\n\n")
                    new_lines.append(f"{indent}iget v5, p0, Landroid/security/KeyStoreSecurityLevel;->mSecurityLevelInt:I\n\n")
                    new_lines.append(f"{indent}invoke-static/range {{v0 .. v5}}, Lcom/ur/manager/UrFrameworkBridge;->maybeGenerateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[BI)Landroid/system/keystore2/KeyMetadata;\n\n")
                    new_lines.append(f"{indent}move-result-object v0\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_gen_fallback\n\n")
                    new_lines.append(f"{indent}return-object v0\n\n")
                    new_lines.append(f"{indent}:cond_ur_gen_fallback\n")
                    new_lines.append(lines[i])
                    patched_gen = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        new_lines.append(lines[i])
        i += 1

    if patched_field and patched_init and patched_setter and patched_gen:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
        return True
    return False


def _patch_keystore2_wukong_a15(file_path):
    """Patch ``lambda$getSecurityLevel$*``, ``deleteKey``, and ``getKeyEntry`` in ``KeyStore2.smali`` for A15."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrFrameworkBridge;->deleteKey" in content:
            print("[ERROR] KeyStore2.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] KeyStore2 read failed: {exc}")
        return False

    patched_sec = False
    patched_delete = False
    patched_pre_get = False
    patched_post_get = False
    new_lines = []
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()

        if stripped.startswith(".method") and _re.search(r"lambda\$getSecurityLevel\$\d+\(ILandroid/system/keystore2/IKeystoreService;\)Landroid/security/KeyStoreSecurityLevel;", stripped):
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                new_lines.append(lines[i])
                m_init = _re.match(r"^invoke-direct \{(v\d+), v\d+\}, Landroid/security/KeyStoreSecurityLevel;-><init>\(Landroid/system/keystore2/IKeystoreSecurityLevel;\)V$", cur)
                if not patched_sec and m_init:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    reg_ksl = m_init.group(1)
                    new_lines.append(f"\n{indent}invoke-virtual {{{reg_ksl}, p0}}, Landroid/security/KeyStoreSecurityLevel;->setSecurityLevelInt(I)V\n")
                    patched_sec = True
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        if stripped.startswith(".method") and "public blacklist deleteKey(Landroid/system/keystore2/KeyDescriptor;)V" in stripped:
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                is_del_anchor = (
                    cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskWrite()V"
                    or bool(_re.match(r"^new-instance v\d+, Landroid/security/KeyStore2\$\$ExternalSyntheticLambda", cur))
                )
                if not patched_delete and is_del_anchor:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}invoke-static {{p1}}, Lcom/ur/manager/UrFrameworkBridge;->deleteKey(Landroid/system/keystore2/KeyDescriptor;)Z\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_del_fallback\n\n")
                    new_lines.append(f"{indent}return-void\n\n")
                    new_lines.append(f"{indent}:cond_ur_del_fallback\n")
                    new_lines.append(lines[i])
                    patched_delete = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        if stripped.startswith(".method") and "public blacklist getKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;" in stripped:
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                is_get_anchor = (
                    cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskRead()V"
                    or bool(_re.match(r"^new-instance v\d+, Landroid/security/KeyStore2\$\$ExternalSyntheticLambda", cur))
                )
                if not patched_pre_get and is_get_anchor:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}invoke-static {{p1}}, Lcom/ur/manager/UrFrameworkBridge;->preGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;\n\n")
                    new_lines.append(f"{indent}move-result-object v0\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_pre_get_miss\n\n")
                    new_lines.append(f"{indent}return-object v0\n\n")
                    new_lines.append(f"{indent}:cond_ur_pre_get_miss\n")
                    new_lines.append(lines[i])
                    patched_pre_get = True
                    i += 1
                    continue
                m_ret = _re.match(r"^return-object (v\d+)$", cur)
                if not patched_post_get and m_ret:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    reg_res = m_ret.group(1)
                    new_lines.append(f"{indent}invoke-static {{p1, {reg_res}}}, Lcom/ur/manager/UrFrameworkBridge;->postGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;\n\n")
                    new_lines.append(f"{indent}move-result-object {reg_res}\n\n")
                    new_lines.append(lines[i])
                    patched_post_get = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        new_lines.append(lines[i])
        i += 1

    if patched_sec and patched_delete and patched_pre_get and patched_post_get:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
        return True
    return False


def _patch_application_package_manager_wukong_a15(file_path):
    """Patch ``hasSystemFeature(String, int)`` at method entry in ``ApplicationPackageManager.smali`` for A15."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrPackageManagerHook;->maybeOverride" in content:
            print("[ERROR] ApplicationPackageManager.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] ApplicationPackageManager read failed: {exc}")
        return False

    patched = False
    new_lines = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith(".method") and "hasSystemFeature(Ljava/lang/String;I)Z" in stripped:
            new_lines.append(lines[i])
            i += 1
            in_annotation = False
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if in_annotation:
                    new_lines.append(lines[i])
                    if cur == ".end annotation":
                        in_annotation = False
                    i += 1
                    continue
                if cur.startswith(".annotation"):
                    in_annotation = True
                    new_lines.append(lines[i])
                    i += 1
                    continue
                if not patched and cur and not cur.startswith((".", "#")):
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}invoke-static {{p1, p2}}, Lcom/ur/manager/UrPackageManagerHook;->maybeOverride(Ljava/lang/String;I)Ljava/lang/Boolean;\n\n")
                    new_lines.append(f"{indent}move-result-object v0\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_pm_orig\n\n")
                    new_lines.append(f"{indent}invoke-virtual {{v0}}, Ljava/lang/Boolean;->booleanValue()Z\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}return v0\n\n")
                    new_lines.append(f"{indent}:cond_ur_pm_orig\n")
                    new_lines.append(lines[i])
                    patched = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue
        new_lines.append(lines[i])
        i += 1

    if patched:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched


def _patch_content_provider_transport_wukong_a15(file_path):
    """Patch ``call`` and ``query`` in ``ContentProvider$Transport.smali`` for A15 HMA settings hooks."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        has_call = "UrHmaPolicyBridge;->maybeSpoofSettingsCall" in content
        has_query = "UrHmaPolicyBridge;->maybeSpoofSettingsQuery" in content
        if has_call and has_query:
            print("[ERROR] ContentProvider$Transport.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] ContentProvider$Transport read failed: {exc}")
        return False

    patched_call = has_call
    patched_query = has_query
    did_patch = False
    new_lines = []
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()

        if not patched_call and stripped.startswith(".method") and "call(Landroid/content/AttributionSource;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;" in stripped:
            m_end = i + 1
            while m_end < len(lines) and not lines[m_end].strip().startswith(".end method"):
                m_end += 1
            method_lines = lines[i:m_end + 1]
            patched_method = _transform_cp_transport_call_a15(method_lines, _re)
            if patched_method is not None:
                new_lines.extend(patched_method)
                patched_call = True
                did_patch = True
            else:
                new_lines.extend(method_lines)
            i = m_end + 1
            continue

        if not patched_query and stripped.startswith(".method") and "query(Landroid/content/AttributionSource;Landroid/net/Uri;[Ljava/lang/String;Landroid/os/Bundle;Landroid/os/ICancellationSignal;)Landroid/database/Cursor;" in stripped:
            new_lines.append(lines[i])
            i += 1
            seen_trace_end = False
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if "Landroid/os/Trace;->traceEnd(J)V" in cur:
                    seen_trace_end = True
                    new_lines.append(lines[i])
                    i += 1
                    continue
                m_ret = _re.match(r"^return-object (v\d+)$", cur)
                if seen_trace_end and not patched_query and m_ret:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    reg_cur = m_ret.group(1)
                    new_lines.append(f"{indent}invoke-static {{p1, p2, {reg_cur}}}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeSpoofSettingsQuery(Ljava/lang/Object;Landroid/net/Uri;Landroid/database/Cursor;)Landroid/database/Cursor;\n\n")
                    new_lines.append(f"{indent}move-result-object {reg_cur}\n\n")
                    new_lines.append(lines[i])
                    patched_query = True
                    did_patch = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        new_lines.append(lines[i])
        i += 1

    if did_patch:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
        return True
    return False


def _transform_cp_transport_call_a15(method_lines, _re):
    """Apply manager-write bypass + settings call spoofing inside ``ContentProvider$Transport.call``."""
    reg_idx = -1
    reg_count = -1
    for idx, line in enumerate(method_lines):
        m = _re.match(r"^\s*\.registers\s+(\d+)\s*$", line)
        if m:
            reg_idx = idx
            reg_count = int(m.group(1))
            break
    if reg_idx == -1 or reg_count < 11 or reg_count + 2 > 16:
        return None

    v_id = reg_count - 6
    v_tmp = reg_count - 5

    try_start_idx = -1
    for idx, line in enumerate(method_lines):
        if line.strip().startswith(":try_start_"):
            try_start_idx = idx
            break
    if try_start_idx == -1:
        return None

    try_end_idx = -1
    for idx in range(try_start_idx + 1, len(method_lines)):
        if method_lines[idx].strip().startswith(":try_end_"):
            try_end_idx = idx
            break
    if try_end_idx == -1:
        return None

    catchall_line_idx = -1
    catchall_label = None
    for idx in range(try_end_idx + 1, len(method_lines)):
        m_ca = _re.match(r"^\s*\.catchall\s+\{.*\}\s+(:[A-Za-z0-9_]+)\s*$", method_lines[idx])
        if m_ca:
            catchall_line_idx = idx
            catchall_label = m_ca.group(1)
            break
        if method_lines[idx].strip() and not method_lines[idx].strip().startswith((".catch", "#")):
            break
    if catchall_line_idx == -1 or not catchall_label:
        return None

    ret_idx = -1
    ret_reg = None
    for idx in range(catchall_line_idx + 1, len(method_lines)):
        m_ret = _re.match(r"^\s*return-object (v\d+)\s*$", method_lines[idx])
        if m_ret:
            ret_idx = idx
            ret_reg = m_ret.group(1)
            break
    if ret_idx == -1:
        return None

    goto_label = None
    in_ca_block = False
    for idx in range(ret_idx + 1, len(method_lines)):
        cur = method_lines[idx].strip()
        if cur == catchall_label:
            in_ca_block = True
            continue
        if in_ca_block:
            m_goto = _re.match(r"^goto(?:/16|/32)?\s+(:goto_[0-9a-fA-F]+)$", cur)
            if m_goto:
                goto_label = m_goto.group(1)
                break
            if cur.startswith(":"):
                break
    if not goto_label:
        return None

    goto_def_idx = -1
    for idx, line in enumerate(method_lines):
        if line.strip() == goto_label:
            goto_def_idx = idx
            break
    if goto_def_idx == -1:
        return None

    indent = _re.match(r"^(\s*)", method_lines[try_start_idx]).group(1)
    reg_indent = _re.match(r"^(\s*)", method_lines[reg_idx]).group(1)
    goto_indent = _re.match(r"^(\s*)", method_lines[goto_def_idx]).group(1)
    ret_indent = _re.match(r"^(\s*)", method_lines[ret_idx]).group(1)

    updated = list(method_lines)
    updated[reg_idx] = f"{reg_indent}.registers {reg_count + 2}\n"

    updated[goto_def_idx + 1:goto_def_idx + 1] = [
        f"{goto_indent}if-eqz v{v_id}, :cond_ur_no_restore_err\n\n",
        f"{goto_indent}iget-object v{v_tmp}, p0, Landroid/content/ContentProvider$Transport;->this$0:Landroid/content/ContentProvider;\n\n",
        f"{goto_indent}invoke-virtual {{v{v_tmp}, v{v_id}}}, Landroid/content/ContentProvider;->restoreCallingIdentity(Landroid/content/ContentProvider$CallingIdentity;)V\n\n",
        f"{goto_indent}:cond_ur_no_restore_err\n",
    ]
    updated[ret_idx:ret_idx] = [
        f"{ret_indent}invoke-static {{p1, p2, p3, p4, {ret_reg}}}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeSpoofSettingsCall(Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;\n\n",
        f"{ret_indent}move-result-object {ret_reg}\n\n",
    ]
    updated[catchall_line_idx + 1:catchall_line_idx + 1] = [
        f"\n{indent}if-eqz v{v_id}, :cond_ur_no_restore_ok\n\n",
        f"{indent}iget-object v{v_tmp}, p0, Landroid/content/ContentProvider$Transport;->this$0:Landroid/content/ContentProvider;\n\n",
        f"{indent}invoke-virtual {{v{v_tmp}, v{v_id}}}, Landroid/content/ContentProvider;->restoreCallingIdentity(Landroid/content/ContentProvider$CallingIdentity;)V\n\n",
        f"{indent}:cond_ur_no_restore_ok\n",
    ]
    updated[try_start_idx + 1:try_start_idx + 1] = [
        f"{indent}invoke-static {{p1, p2, p3, p4}}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldExecuteSettingsCallAsManager(Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Z\n\n",
        f"{indent}move-result v{v_tmp}\n\n",
        f"{indent}if-eqz v{v_tmp}, :cond_ur_call_normal\n\n",
        f"{indent}iget-object v{v_tmp}, p0, Landroid/content/ContentProvider$Transport;->this$0:Landroid/content/ContentProvider;\n\n",
        f"{indent}invoke-virtual {{v{v_tmp}}}, Landroid/content/ContentProvider;->clearCallingIdentity()Landroid/content/ContentProvider$CallingIdentity;\n\n",
        f"{indent}move-result-object v{v_id}\n\n",
        f"{indent}:cond_ur_call_normal\n",
    ]
    updated[try_start_idx:try_start_idx] = [
        f"{indent}const/4 v{v_id}, 0x0\n\n",
    ]
    return updated


def _patch_pms_wukong_a15(file_path):
    """Patch ``PackageManagerService.systemReady()`` to register HMA policy sync receiver."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrHmaPolicyBridge;->registerPolicySyncReceiver" in content:
            print("[ERROR] PackageManagerService.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] PackageManagerService read failed: {exc}")
        return False

    patched = False
    new_lines = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped == ".method public systemReady()V":
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched and cur == "return-void":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}move-object/from16 v0, p0\n\n")
                    new_lines.append(f"{indent}iget-object v0, v0, Lcom/android/server/pm/PackageManagerService;->mContext:Landroid/content/Context;\n\n")
                    new_lines.append(f"{indent}invoke-static {{v0}}, Lcom/ur/manager/UrHmaPolicyBridge;->registerPolicySyncReceiver(Landroid/content/Context;)V\n\n")
                    new_lines.append(lines[i])
                    patched = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue
        new_lines.append(lines[i])
        i += 1

    if patched:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched


def _patch_apps_filter_base_wukong_a15(file_path):
    """Patch ``AppsFilterBase.shouldFilterApplication`` to enforce HMA package hiding."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrHmaPolicyBridge;->shouldHidePackageForUid" in content:
            print("[ERROR] AppsFilterBase.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] AppsFilterBase read failed: {exc}")
        return False

    patched = False
    new_lines = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith(".method") and "shouldFilterApplication(Lcom/android/server/pm/snapshot/PackageDataSnapshot;ILjava/lang/Object;Lcom/android/server/pm/pkg/PackageStateInternal;I)Z" in stripped:
            new_lines.append(lines[i])
            i += 1
            in_annotation = False
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if in_annotation:
                    new_lines.append(lines[i])
                    if cur == ".end annotation":
                        in_annotation = False
                    i += 1
                    continue
                if cur.startswith(".annotation"):
                    in_annotation = True
                    new_lines.append(lines[i])
                    i += 1
                    continue
                if not patched and cur and not cur.startswith((".", "#")):
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}move-object/from16 v0, p4\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_af_skip\n\n")
                    new_lines.append(f"{indent}invoke-interface {{v0}}, Lcom/android/server/pm/pkg/PackageStateInternal;->getPackageName()Ljava/lang/String;\n\n")
                    new_lines.append(f"{indent}move-result-object v1\n\n")
                    new_lines.append(f"{indent}invoke-interface {{v0}}, Lcom/android/server/pm/pkg/PackageStateInternal;->isSystem()Z\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}move/from16 v2, p2\n\n")
                    new_lines.append(f"{indent}invoke-static {{v2, v1, v0}}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHidePackageForUid(ILjava/lang/String;Z)Z\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_af_skip\n\n")
                    new_lines.append(f"{indent}const/4 v0, 0x1\n\n")
                    new_lines.append(f"{indent}return v0\n\n")
                    new_lines.append(f"{indent}:cond_ur_af_skip\n")
                    new_lines.append(lines[i])
                    patched = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue
        new_lines.append(lines[i])
        i += 1

    if patched:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched


def _patch_computer_engine_wukong_a15(file_path):
    """Patch ``ComputerEngine.getPackageStates()`` to filter hidden packages per calling UID."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        if "UrHmaPolicyBridge;->maybeFilterPackageStateMapForCallingUid" in content:
            print("[ERROR] ComputerEngine.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] ComputerEngine read failed: {exc}")
        return False

    patched = False
    new_lines = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped == ".method public getPackageStates()Landroid/util/ArrayMap;":
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                m_ret = _re.match(r"^return-object (v\d+)$", cur)
                if not patched and m_ret:
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    reg_map = m_ret.group(1)
                    new_lines.append(f"{indent}invoke-static {{{reg_map}}}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeFilterPackageStateMapForCallingUid(Landroid/util/ArrayMap;)Landroid/util/ArrayMap;\n\n")
                    new_lines.append(f"{indent}move-result-object {reg_map}\n\n")
                    new_lines.append(lines[i])
                    patched = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue
        new_lines.append(lines[i])
        i += 1

    if patched:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
    return patched


def _patch_accessibility_manager_service_wukong_a15(file_path):
    """Patch ``addClient``, ``getEnabledAccessibilityServiceList``, and ``getInstalledAccessibilityServiceList``."""
    import re as _re
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        has_state = "UrHmaPolicyBridge;->maybeSpoofAccessibilityState" in content
        has_hide = "UrHmaPolicyBridge;->shouldHideAccessibilityForUid" in content
        if has_state and has_hide:
            print("[ERROR] AccessibilityManagerService.smali already patched")
            return False
        lines = content.splitlines(keepends=True)
    except Exception as exc:
        print(f"\n[ERROR] AccessibilityManagerService read failed: {exc}")
        return False

    patched_add_client = False
    patched_enabled = False
    patched_installed = False
    new_lines = []
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()

        if not has_state and stripped == ".method public addClient(Landroid/view/accessibility/IAccessibilityManagerClient;I)J":
            new_lines.append(lines[i])
            i += 1
            add_count = 0
            ret_regs_order = []
            ret_indent = "    "
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                m_ret = _re.match(r"^return-wide v(\d+)$", cur)
                if m_ret:
                    v_lo = int(m_ret.group(1))
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    ret_indent = indent or ret_indent
                    if v_lo not in ret_regs_order:
                        ret_regs_order.append(v_lo)
                    # Jump out of any enclosing synchronized/.catchall block so ART verifier
                    # never sees a throwing call after monitor-exit or clobbers mLock (v0 on A15).
                    new_lines.append(f"{indent}goto/16 :ur_a11y_ret_v{v_lo}\n")
                    add_count += 1
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if add_count > 0:
                for v_lo in ret_regs_order:
                    v_hi = v_lo + 1
                    new_lines.append(f"\n{ret_indent}:ur_a11y_ret_v{v_lo}\n")
                    if v_hi <= 15:
                        v_uid = 0 if v_lo >= 1 else 2
                        new_lines.append(f"{ret_indent}invoke-static {{}}, Landroid/os/Binder;->getCallingUid()I\n\n")
                        new_lines.append(f"{ret_indent}move-result v{v_uid}\n\n")
                        new_lines.append(f"{ret_indent}invoke-static {{v{v_uid}, v{v_lo}, v{v_hi}}}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeSpoofAccessibilityState(IJ)J\n\n")
                        new_lines.append(f"{ret_indent}move-result-wide v{v_lo}\n\n")
                        new_lines.append(f"{ret_indent}return-wide v{v_lo}\n")
                    else:
                        new_lines.append(f"{ret_indent}move-wide/from16 v0, v{v_lo}\n\n")
                        new_lines.append(f"{ret_indent}invoke-static {{}}, Landroid/os/Binder;->getCallingUid()I\n\n")
                        new_lines.append(f"{ret_indent}move-result v2\n\n")
                        new_lines.append(f"{ret_indent}invoke-static {{v2, v0, v1}}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeSpoofAccessibilityState(IJ)J\n\n")
                        new_lines.append(f"{ret_indent}move-result-wide v0\n\n")
                        new_lines.append(f"{ret_indent}return-wide v0\n")
                patched_add_client = True
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        if not has_hide and stripped == ".method public getEnabledAccessibilityServiceList(II)Ljava/util/List;":
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched_enabled and cur == "iget-object v0, p0, Lcom/android/server/accessibility/AccessibilityManagerService;->mLock:Ljava/lang/Object;":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}invoke-static {{}}, Landroid/os/Binder;->getCallingUid()I\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}invoke-static {{v0}}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHideAccessibilityForUid(I)Z\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_a11y_enabled_orig\n\n")
                    new_lines.append(f"{indent}invoke-static {{}}, Ljava/util/Collections;->emptyList()Ljava/util/List;\n\n")
                    new_lines.append(f"{indent}move-result-object v0\n\n")
                    new_lines.append(f"{indent}return-object v0\n\n")
                    new_lines.append(f"{indent}:cond_ur_a11y_enabled_orig\n")
                    new_lines.append(lines[i])
                    patched_enabled = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        if not has_hide and stripped == ".method public getInstalledAccessibilityServiceList(I)Landroid/content/pm/ParceledListSlice;":
            new_lines.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                if not patched_installed and cur == "iget-object v0, p0, Lcom/android/server/accessibility/AccessibilityManagerService;->mLock:Ljava/lang/Object;":
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}invoke-static {{}}, Landroid/os/Binder;->getCallingUid()I\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}invoke-static {{v0}}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHideAccessibilityForUid(I)Z\n\n")
                    new_lines.append(f"{indent}move-result v0\n\n")
                    new_lines.append(f"{indent}if-eqz v0, :cond_ur_a11y_installed_orig\n\n")
                    new_lines.append(f"{indent}invoke-static {{}}, Landroid/content/pm/ParceledListSlice;->emptyList()Landroid/content/pm/ParceledListSlice;\n\n")
                    new_lines.append(f"{indent}move-result-object v0\n\n")
                    new_lines.append(f"{indent}return-object v0\n\n")
                    new_lines.append(f"{indent}:cond_ur_a11y_installed_orig\n")
                    new_lines.append(lines[i])
                    patched_installed = True
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if i < len(lines):
                new_lines.append(lines[i])
                i += 1
            continue

        new_lines.append(lines[i])
        i += 1

    if patched_add_client or patched_enabled or patched_installed:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write("".join(new_lines))
        return True
    return False


def _find_smali(root_dir, filename):
    """Locate ``filename`` anywhere under ``root_dir``.

    Returns the absolute path string or ``None`` if not found. Walks every
    ``smali_classes*`` subtree so callers do not need to know which dex the
    class was packed into.
    """
    if not root_dir or not filename or not os.path.isdir(root_dir):
        return None
    for dirpath, _dirnames, filenames in os.walk(root_dir):
        if filename in filenames:
            return os.path.join(dirpath, filename)
    return None


def _copy_settings_helper_smali(source: str, target_dir: str) -> bool:
    import shutil as _shutil
    try:
        os.makedirs(target_dir, exist_ok=True)
        _shutil.copy2(source, os.path.join(target_dir, "SettingsHelper.smali"))
        return True
    except Exception:
        return False


def _resolve_dfs_settings_helper() -> str:
    """Locate ``bin/dfs/SettingsHelper.smali`` relative to ``tool.py``."""
    here = os.path.abspath(__file__)
    base = os.path.dirname(here)
    for _ in range(3):
        candidate = os.path.join(base, "bin", "dfs", "SettingsHelper.smali")
        if os.path.isfile(candidate):
            return candidate
        base = os.path.dirname(base)
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(here))),
        "bin", "dfs", "SettingsHelper.smali",
    )


def _pick_framework_helper_dir(fw_root: str, preferred_dex: str) -> str:
    """Choose the ``android/preference`` directory under ``fw_root`` for SettingsHelper."""
    existing = _find_smali(fw_root, "SettingsHelper.smali")
    if existing:
        return os.path.dirname(existing)
    if preferred_dex and os.path.isdir(os.path.join(fw_root, preferred_dex)):
        return os.path.join(fw_root, preferred_dex, "android", "preference")
    if os.path.isdir(fw_root):
        dex_dirs = []
        for entry in os.listdir(fw_root):
            full = os.path.join(fw_root, entry)
            if not os.path.isdir(full) or not entry.startswith("smali_classes"):
                continue
            suffix = entry[len("smali_classes"):]
            order = 1 if suffix == "" else (int(suffix) if suffix.isdigit() else 0)
            dex_dirs.append((order, entry))
        if dex_dirs:
            dex_dirs.sort()
            return os.path.join(fw_root, dex_dirs[-1][1], "android", "preference")
    return os.path.join(fw_root, preferred_dex, "android", "preference")


def _inject_flag_secure_prologue(path: str, method_specs: list[tuple[str, list[str]]]) -> str:
    """Idempotently inject flag-secure bypass snippets right after method headers.

    Returns ``"patched"``, ``"skipped"`` (already patched), or ``"not_found"``.
    """
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    out: list[str] = []
    i = 0
    n = len(lines)
    patched = 0
    already_patched = 0
    guard_token = "Landroid/preference/SettingsHelper;->getIntofSettings(Ljava/lang/String;)I"

    while i < n:
        stripped = lines[i].strip()
        if stripped.startswith(".method "):
            matched_snippet = None
            for sig, snippet in method_specs:
                if sig in stripped:
                    matched_snippet = snippet
                    break

            m_end = i + 1
            while m_end < n and not lines[m_end].strip().startswith(".end method"):
                m_end += 1
            block_end = min(m_end + 1, n)
            block = lines[i:block_end]

            if matched_snippet is not None:
                if any(guard_token in ln for ln in block):
                    already_patched += 1
                    out.extend(block)
                else:
                    ann_depth = 0
                    insert_rel = len(block) - 1 if m_end < n else len(block)
                    for rel in range(1, len(block)):
                        s = block[rel].strip()
                        if s.startswith(".annotation"):
                            ann_depth += 1
                            continue
                        if s.startswith(".end annotation"):
                            ann_depth = max(0, ann_depth - 1)
                            continue
                        if ann_depth > 0:
                            continue
                        if not s or s.startswith(("#", ".registers", ".locals", ".param", ".end param", ".prologue")):
                            continue
                        insert_rel = rel
                        break
                    out.extend(block[:insert_rel])
                    out.extend(matched_snippet)
                    out.extend(block[insert_rel:])
                    patched += 1
            else:
                out.extend(block)

            i = block_end
            continue

        out.append(lines[i])
        i += 1

    if patched > 0:
        with open(path, "w", encoding="utf-8", errors="ignore") as f:
            f.writelines(out)
        return "patched"
    if already_patched > 0:
        return "skipped"
    return "not_found"


def _build_flag_secure_specs(settings_key: str = "disable_flag_secure"):
    """Build smali target specs for the 5 framework/services files."""
    def _bool_guard(label: str, ret_val: str) -> list[str]:
        return [
            f'    const-string/jumbo v0, "{settings_key}"\n',
            "    invoke-static {v0}, Landroid/preference/SettingsHelper;->getIntofSettings(Ljava/lang/String;)I\n",
            "    move-result v0\n",
            f"    if-eqz v0, :{label}\n",
            f"    const/4 v0, {ret_val}\n",
            "    return v0\n",
            f"    :{label}\n",
        ]

    return [
        (
            "miui_services",
            "WindowManagerServiceImpl.smali",
            [
                (
                    "notAllowCaptureDisplay(Lcom/android/server/wm/RootWindowContainer;I)Z",
                    _bool_guard("cond_dfs_wms_impl", "0x0"),
                ),
            ],
        ),
        (
            "services",
            "DevicePolicyCacheImpl.smali",
            [
                (
                    "isScreenCaptureAllowed(I)Z",
                    _bool_guard("cond_dfs_dpc_impl", "0x1"),
                ),
            ],
        ),
        (
            "services",
            "DevicePolicyManagerService.smali",
            [
                (
                    "getScreenCaptureDisabled(Landroid/content/ComponentName;IZ)Z",
                    _bool_guard("cond_dfs_dpm_get", "0x0"),
                ),
                (
                    "setScreenCaptureDisabled(Landroid/content/ComponentName;Ljava/lang/String;ZZ)V",
                    [
                        f'    const-string/jumbo v0, "{settings_key}"\n',
                        "    invoke-static {v0}, Landroid/preference/SettingsHelper;->getIntofSettings(Ljava/lang/String;)I\n",
                        "    move-result v0\n",
                        "    if-eqz v0, :cond_dfs_dpm_set\n",
                        "    return-void\n",
                        "    :cond_dfs_dpm_set\n",
                    ],
                ),
            ],
        ),
        (
            "services",
            "WindowManagerService.smali",
            [
                (
                    "notifyScreenshotListeners(I)Ljava/util/List;",
                    [
                        f'    const-string/jumbo v0, "{settings_key}"\n',
                        "    invoke-static {v0}, Landroid/preference/SettingsHelper;->getIntofSettings(Ljava/lang/String;)I\n",
                        "    move-result v0\n",
                        "    if-eqz v0, :cond_dfs_wms_notify\n",
                        "    invoke-static {}, Ljava/util/Collections;->emptyList()Ljava/util/List;\n",
                        "    move-result-object v0\n",
                        "    return-object v0\n",
                        "    :cond_dfs_wms_notify\n",
                    ],
                ),
            ],
        ),
        (
            "services",
            "WindowState.smali",
            [
                (
                    "isSecureLocked()Z",
                    _bool_guard("cond_dfs_win_state", "0x0"),
                ),
            ],
        ),
    ]


def _disable_flag_secure_common(
    work_dir: str,
    tag: str,
    preferred_helper_dex: str = "smali_classes3",
    settings_key: str = "disable_flag_secure",
) -> None:
    """Shared idempotent FLAG_SECURE patcher for Android 14 / 15 / 16."""
    print(f"\n{tag}")

    source_dir = (
        work_dir
        if os.path.basename(work_dir.rstrip(os.sep)) == "Source"
        else os.path.join(work_dir, "Source")
        if os.path.isdir(os.path.join(work_dir, "Source"))
        else work_dir
    )
    fw_root = os.path.join(source_dir, "framework_unpacked")
    sv_root = os.path.join(source_dir, "services_unpacked")
    mi_root = os.path.join(source_dir, "miui_services_unpacked")

    total = 0
    source_helper = _resolve_dfs_settings_helper()
    helper_dir = _pick_framework_helper_dir(fw_root, preferred_helper_dex)
    helper_dex_name = os.path.basename(os.path.dirname(os.path.dirname(helper_dir)))
    if _copy_settings_helper_smali(source_helper, helper_dir):
        total += 1
        print(f"{tag} [OK] Copied SettingsHelper.smali to {helper_dex_name}")
    else:
        print(f"{tag} [ERROR] Failed to copy SettingsHelper.smali from {source_helper}")

    roots = {
        "services": sv_root,
        "miui_services": mi_root,
    }
    for root_key, filename, method_specs in _build_flag_secure_specs(settings_key):
        path = _find_smali(roots[root_key], filename)
        if not path or not os.path.isfile(path):
            print(f"{tag} [ERROR] File not found: {filename}")
            continue
        try:
            status = _inject_flag_secure_prologue(path, method_specs)
            if status == "patched":
                total += 1
                print(f"{tag} [OK] Patched {filename}")
            elif status == "skipped":
                print(f"{tag} [SKIP] Already patched {filename}")
            else:
                print(f"{tag} [WARN] Target method not found in {filename}")
        except Exception as exc:
            print(f"{tag} [ERROR] Failed to patch {filename}: {exc}")

    print(f"{tag} Done. Files processed: {total}")


def disable_flag_secure_a16(work_dir, settings=None) -> None:
    """Disable FLAG_SECURE for Android 16."""
    _disable_flag_secure_common(
        work_dir,
        "[disable_flag_secure_a16]",
        preferred_helper_dex="smali_classes6",
        settings_key="disable_flag_secure",
    )


def disable_flag_secure_a14_15(work_dir, settings=None) -> None:
    """Disable FLAG_SECURE for Android 14/15."""
    _disable_flag_secure_common(
        work_dir,
        "[disable_flag_secure_a14_15]",
        preferred_helper_dex="smali_classes3",
        settings_key="disable_flag_secure",
    )


def disable_flag_secure_a15(work_dir, settings=None) -> None:
    """Disable FLAG_SECURE for Android 15."""
    _disable_flag_secure_common(
        work_dir,
        "[disable_flag_secure_a15]",
        preferred_helper_dex="smali_classes3",
        settings_key="disable_flag_secure",
    )


def disable_flag_secure_a14(work_dir, settings=None) -> None:
    """Disable FLAG_SECURE for Android 14."""
    disable_flag_secure_a14_15(work_dir, settings)


def disable_flag_secure_legacy(work_dir, settings=None) -> None:
    """Disable FLAG_SECURE for older Android versions."""
    print("[disable_flag_secure_legacy] Not implemented")


def _a16_find_one(root: str, filename: str):
    """Return the first match of ``filename`` under ``root`` (or ``None``).

    Mirror of UsagiBuildRom's inner helper. Uses ``os.walk`` so the result is
    deterministic (BFS, same order on every OS).
    """
    if not root or not os.path.isdir(root):
        return None
    for r, _dirs, files in os.walk(root):
        if filename in files:
            return os.path.join(r, filename)
    return None


def _a16_overwrite(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _a16_read_lines(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read().splitlines(True)


def _a16_p(*args) -> None:
    print(" ".join(str(x) for x in args))


def _disable_signature_verification_common(work_dir: str, version_label: str) -> None:
    """Shared smali-only Disable Signature Verification patcher for Android 15 & 16."""
    import re

    def _prev_non_empty(items):
        k = len(items) - 1
        while k >= 0 and items[k].strip() == "":
            k -= 1
        return items[k].strip() if k >= 0 else ""

    def _next_non_empty(lines, start):
        k = start
        while k < len(lines) and (lines[k].strip() == "" or lines[k].strip().startswith((".line", ".local", ".end local", ".restart local", ".prologue", "#"))):
            k += 1
        return (k, lines[k].strip()) if k < len(lines) else (-1, "")

    def patch_packageparser(fw_root: str) -> None:
        tgt = _a16_find_one(fw_root, "PackageParser.smali")
        if not tgt:
            _a16_p(f"  ⚠️ Không thấy PackageParser.smali trong {fw_root}")
            return
        lines = _a16_read_lines(tgt)
        out, in_collect, in_common, changed = [], False, False, 0
        for idx, line in enumerate(lines):
            s = line.strip()
            if s.startswith(".method") and "collectCertificates(" in s and s.endswith("Z)V"):
                in_collect = True
            elif in_collect and s.startswith(".end method"):
                in_collect = False
            if in_collect and s.startswith("if-eqz p2"):
                if _prev_non_empty(out) != "const/4 p2, 0x1":
                    out.append("    const/4 p2, 0x1\n")
                    changed += 1
            if s.startswith(".method") and "parseBaseApkCommon(" in s:
                in_common = True
            elif in_common and s.startswith(".end method"):
                in_common = False
            if in_common:
                m_nez = re.match(r"^if-nez (v\d+), :[A-Za-z0-9_]+$", s)
                if m_nez:
                    window = "".join(lines[idx + 1:min(len(lines), idx + 15)])
                    if "<manifest> specifies bad sharedUserId name" in window:
                        reg = m_nez.group(1)
                        guard = f"const/4 {reg}, 0x1"
                        if _prev_non_empty(out) != guard:
                            out.append(f"    {guard}\n")
                            changed += 1
            out.append(line)
        if changed:
            _a16_overwrite(tgt, "".join(out))
            _a16_p(f"  ✅ PackageParser.smali patched ({changed} spot(s))")
        else:
            _a16_p("  ℹ️ PackageParser.smali không cần thay đổi")

        tgt2 = _a16_find_one(fw_root, "PackageParser$PackageParserException.smali")
        if tgt2:
            lines = _a16_read_lines(tgt2)
            out, changed2 = [], 0
            for line in lines:
                if "iput p1, p0, Landroid/content/pm/PackageParser$PackageParserException;->error:I" in line:
                    if _prev_non_empty(out) != "const/4 p1, 0x0":
                        out.append("    const/4 p1, 0x0\n")
                        changed2 += 1
                out.append(line)
            if changed2:
                _a16_overwrite(tgt2, "".join(out))
                _a16_p("  ✅ PackageParser$PackageParserException.smali patched")

        for fn in ("PackageParser$SigningDetails.smali", "SigningDetails.smali"):
            tgt3 = _a16_find_one(fw_root, fn)
            if not tgt3:
                continue
            txt = open(tgt3, "r", encoding="utf-8").read()
            orig = txt
            txt = re.sub(
                r"(\.method[^\n]*(?:checkCapability|hasAncestorOrSelf)[^\n]*\)Z\n)(.*?)(\.end method)",
                r"\1    .locals 1\n    const/4 v0, 0x1\n    return v0\n\3",
                txt,
                flags=re.DOTALL,
            )
            if txt != orig:
                _a16_overwrite(tgt3, txt)
                _a16_p(f"  ✅ {fn} patched")

    def patch_v2_verifier(fw_root: str) -> None:
        tgt = _a16_find_one(fw_root, "ApkSignatureSchemeV2Verifier.smali")
        if not tgt:
            _a16_p("  ⚠️ Không thấy ApkSignatureSchemeV2Verifier.smali")
            return
        lines = _a16_read_lines(tgt)
        out, in_m, iseq_idxs, fallback_idxs = [], False, [], []
        last_was_isequal = False
        already_patched = False
        for line in lines:
            s = line.strip()
            if (
                s.startswith(".method")
                and "verifySigner(Ljava/nio/ByteBuffer;Ljava/util/Map;Ljava/security/cert/CertificateFactory;)" in s
            ):
                in_m = True
                last_was_isequal = False
            elif in_m and s.startswith(".end method"):
                in_m = False
                last_was_isequal = False
            if in_m:
                if "Ljava/security/MessageDigest;->isEqual([B[B)Z" in s:
                    last_was_isequal = True
                elif last_was_isequal and re.match(r"^const/4 v\d+, 0x1$", s):
                    already_patched = True
                    last_was_isequal = False
                elif s.startswith("move-result "):
                    m_mv = re.match(r"^move-result (v\d+)$", s)
                    if m_mv:
                        if last_was_isequal:
                            iseq_idxs.append((len(out), m_mv.group(1)))
                        elif m_mv.group(1) == "v0":
                            fallback_idxs.append((len(out), "v0"))
                    last_was_isequal = False
                elif s and not s.startswith((".line", "#")):
                    last_was_isequal = False
            out.append(line)
        target = iseq_idxs[-1] if iseq_idxs else (fallback_idxs[-1] if (not already_patched and fallback_idxs) else None)
        if target is not None:
            pos, reg = target
            out[pos] = f"    const/4 {reg}, 0x1\n"
            _a16_overwrite(tgt, "".join(out))
            _a16_p(f"  ✅ ApkSignatureSchemeV2Verifier.smali patched ({reg}=1)")

    def patch_v3_verifier(fw_root: str) -> None:
        tgt = _a16_find_one(fw_root, "ApkSignatureSchemeV3Verifier.smali")
        if not tgt:
            _a16_p("  ⚠️ Không thấy ApkSignatureSchemeV3Verifier.smali")
            return
        lines = _a16_read_lines(tgt)
        out, in_m, changed = [], False, False
        for line in lines:
            s = line.strip()
            if (
                s.startswith(".method")
                and "verifySigner(Ljava/nio/ByteBuffer;Ljava/util/Map;Ljava/security/cert/CertificateFactory;)" in s
            ):
                in_m = True
            elif in_m and s.startswith(".end method"):
                in_m = False
            if in_m:
                m_mv = re.match(r"^move-result (v\d+)$", s)
                if m_mv and "Ljava/security/MessageDigest;->isEqual([B[B)Z" in _prev_non_empty(out):
                    out.append(f"    const/4 {m_mv.group(1)}, 0x1\n")
                    changed = True
                    continue
            out.append(line)
        if changed:
            _a16_overwrite(tgt, "".join(out))
            _a16_p("  ✅ ApkSignatureSchemeV3Verifier.smali patched")

    def patch_apksignatureverifier(fw_root: str) -> None:
        tgt = _a16_find_one(fw_root, "ApkSignatureVerifier.smali")
        if not tgt:
            _a16_p("  ⚠️ Không thấy ApkSignatureVerifier.smali")
            return
        lines = _a16_read_lines(tgt)
        out, in_m, changed = [], False, False
        for line in lines:
            s = line.strip()
            if s.startswith(".method") and "getMinimumSignatureSchemeVersionForTargetSdk" in s:
                in_m = True
                out.append(line)
                out.append("    .locals 1\n")
                out.append("    const/4 v0, 0x0\n")
                out.append("    return v0\n")
                changed = True
                continue
            elif in_m and s.startswith(".end method"):
                out.append(line)
                in_m = False
                continue
            elif in_m:
                continue
            if "invoke-static {p0, p1, p3}, Landroid/util/apk/ApkSignatureVerifier;->verifyV1Signature(" in s:
                if _prev_non_empty(out) != "const p3, 0x0":
                    out.append("    const p3, 0x0\n")
                    changed = True
            out.append(line)
        if changed:
            _a16_overwrite(tgt, "".join(out))
            _a16_p("  ✅ ApkSignatureVerifier.smali patched")

    def patch_apksigningblockutils(fw_root: str) -> None:
        tgt = _a16_find_one(fw_root, "ApkSigningBlockUtils.smali")
        if not tgt:
            _a16_p("  ⚠️ Không thấy ApkSigningBlockUtils.smali")
            return
        lines = _a16_read_lines(tgt)
        out, in_m, changed = [], False, False
        for line in lines:
            s = line.strip()
            if s.startswith(".method") and "verifyIntegrityFor1MbChunkBasedAlgorithm" in s:
                in_m = True
            elif in_m and s.startswith(".end method"):
                in_m = False
            if in_m:
                m_mv = re.match(r"^move-result (v\d+)$", s)
                if m_mv and "Ljava/security/MessageDigest;->isEqual([B[B)Z" in _prev_non_empty(out):
                    out.append(f"    const/4 {m_mv.group(1)}, 0x1\n")
                    changed = True
                    continue
            out.append(line)
        if changed:
            _a16_overwrite(tgt, "".join(out))
            _a16_p("  ✅ ApkSigningBlockUtils.smali patched")

    def patch_strictjar(fw_root: str) -> None:
        v = _a16_find_one(fw_root, "StrictJarVerifier.smali")
        if v:
            lines = _a16_read_lines(v)
            out, in_m, changed = [], False, False
            for line in lines:
                s = line.strip()
                if s.startswith(".method") and "verifyMessageDigest" in s and s.endswith("Z"):
                    in_m = True
                    out.append(line)
                    out.append("    .locals 1\n")
                    out.append("    const/4 v0, 0x1\n")
                    out.append("    return v0\n")
                    changed = True
                    continue
                if in_m and s.startswith(".end method"):
                    out.append(line)
                    in_m = False
                    continue
                if in_m:
                    continue
                out.append(line)
            if changed:
                _a16_overwrite(v, "".join(out))
                _a16_p("  ✅ StrictJarVerifier.smali patched")

        f = _a16_find_one(fw_root, "StrictJarFile.smali")
        if f:
            lines = _a16_read_lines(f)
            out, in_m, changed = [], False, False
            skip_idxs = set()
            for idx, line in enumerate(lines):
                s = line.strip()
                if s.startswith(".method") and "<init>(Ljava/lang/String;Ljava/io/FileDescriptor;ZZ)V" in s:
                    in_m = True
                elif in_m and s.startswith(".end method"):
                    in_m = False
                if in_m and "Landroid/util/jar/StrictJarFile;->findEntry(Ljava/lang/String;)Ljava/util/zip/ZipEntry;" in s:
                    k1, s1 = _next_non_empty(lines, idx + 1)
                    m_mv = re.match(r"^move-result-object (v\d+)$", s1)
                    if m_mv:
                        reg = m_mv.group(1)
                        k2, s2 = _next_non_empty(lines, k1 + 1)
                        if re.match(rf"^if-eqz {reg}, :[A-Za-z0-9_]+$", s2):
                            _, s3 = _next_non_empty(lines, k2 + 1)
                            if s3.startswith("goto"):
                                skip_idxs.add(k2)
                                changed = True
            for idx, line in enumerate(lines):
                if idx not in skip_idxs:
                    out.append(line)
            if changed:
                _a16_overwrite(f, "".join(out))
                _a16_p("  ✅ StrictJarFile.smali patched")

        parsing_file = _a16_find_one(fw_root, "ParsingPackageUtils.smali")
        if parsing_file:
            lines = _a16_read_lines(parsing_file)
            insert_before = {}
            in_parse_su = False
            for idx, line in enumerate(lines):
                s = line.strip()
                if s.startswith(".method") and "parseSharedUser(" in s:
                    in_parse_su = True
                elif in_parse_su and s.startswith(".end method"):
                    in_parse_su = False
                if in_parse_su and "Landroid/content/pm/parsing/result/ParseResult;->isError()Z" in s:
                    k1, s1 = _next_non_empty(lines, idx + 1)
                    m_mv = re.match(r"^move-result (v\d+)$", s1)
                    if m_mv:
                        reg = m_mv.group(1)
                        k2, s2 = _next_non_empty(lines, k1 + 1)
                        if re.match(rf"^if-eqz {reg}, :[A-Za-z0-9_]+$", s2):
                            guard = f"const/4 {reg}, 0x0"
                            if _prev_non_empty(lines[:k2]) != guard:
                                insert_before[k2] = f"    {guard}\n"
            if insert_before:
                out = []
                for idx, line in enumerate(lines):
                    if idx in insert_before:
                        out.append(insert_before[idx])
                    out.append(line)
                _a16_overwrite(parsing_file, "".join(out))
                _a16_p("  ✅ ParsingPackageUtils.smali patched")

    def patch_services(sv_root: str) -> None:
        f1 = _a16_find_one(sv_root, "PackageManagerServiceUtils.smali")
        if f1:
            lines = _a16_read_lines(f1)
            out, in_m, changed = [], False, False
            for ln in lines:
                s = ln.strip()
                if s.startswith(".method") and "checkDowngrade" in s and s.endswith("V"):
                    in_m = True
                    out.append(ln)
                    out.append("    .locals 0\n    return-void\n")
                    changed = True
                    continue
                if in_m and s.startswith(".end method"):
                    out.append(ln)
                    in_m = False
                    continue
                if in_m:
                    continue
                out.append(ln)
            if changed:
                _a16_overwrite(f1, "".join(out))
                _a16_p("  ✅ PackageManagerServiceUtils.smali patched")

        f2 = _a16_find_one(sv_root, "KeySetManagerService.smali")
        if f2:
            lines = _a16_read_lines(f2)
            out, in_m, changed = [], False, False
            for ln in lines:
                s = ln.strip()
                if s.startswith(".method") and "shouldCheckUpgradeKeySetLocked" in s and s.endswith("Z"):
                    in_m = True
                    out.append(ln)
                    out.append("    .locals 1\n    const/4 v0, 0x0\n    return v0\n")
                    changed = True
                    continue
                if in_m and s.startswith(".end method"):
                    out.append(ln)
                    in_m = False
                    continue
                if in_m:
                    continue
                out.append(ln)
            if changed:
                _a16_overwrite(f2, "".join(out))
                _a16_p("  ✅ KeySetManagerService.smali patched")

        f3 = _a16_find_one(sv_root, "InstallPackageHelper.smali")
        if f3:
            lines = _a16_read_lines(f3)
            insert_before = {}
            for idx, ln in enumerate(lines):
                s = ln.strip()
                if re.match(r"^invoke-virtual \{v\d+, v\d+\}, Ljava/lang/Object;->equals\(Ljava/lang/Object;\)Z$", s):
                    k1, s1 = _next_non_empty(lines, idx + 1)
                    m_mv = re.match(r"^move-result (v\d+)$", s1)
                    if not m_mv:
                        continue
                    reg = m_mv.group(1)
                    # Scan up to 10 lines ahead for if-eqz (A15) or if-nez (A16)
                    k_branch = -1
                    branch_kind = None
                    for off in range(k1 + 1, min(len(lines), k1 + 10)):
                        cs = lines[off].strip()
                        if re.match(rf"^if-eqz {reg}, :[A-Za-z0-9_]+$", cs):
                            k_branch = off
                            branch_kind = "eqz"
                            break
                        if re.match(rf"^if-nez {reg}, :[A-Za-z0-9_]+$", cs):
                            k_branch = off
                            branch_kind = "nez"
                            break
                    if k_branch == -1:
                        continue
                    _, after_branch = _next_non_empty(lines, k_branch + 1)
                    window_after = "".join(lines[k_branch + 1:min(len(lines), k_branch + 12)])
                    if (
                        (branch_kind == "eqz" and "isLeavingSharedUser()Z" in after_branch)
                        or (branch_kind == "nez" and '"<nothing>"' in window_after and "isArchivedOnAnyUser" in "".join(lines[k_branch + 1:min(len(lines), k_branch + 30)]))
                    ):
                        guard = f"const/4 {reg}, 0x1"
                        if _prev_non_empty(lines[:k_branch]) != guard:
                            insert_before[k_branch] = f"    {guard}\n"
            if insert_before:
                out = []
                for idx, ln in enumerate(lines):
                    if idx in insert_before:
                        out.append(insert_before[idx])
                    out.append(ln)
                _a16_overwrite(f3, "".join(out))
                _a16_p(f"  ✅ InstallPackageHelper.smali patched ({len(insert_before)} spot(s))")

        f4 = _a16_find_one(sv_root, "ReconcilePackageUtils.smali")
        if f4:
            lines = _a16_read_lines(f4)
            out, in_clinit, changed = [], False, False
            for ln in lines:
                s = ln.strip()
                if s.startswith(".method") and "<clinit>()V" in s:
                    in_clinit = True
                elif in_clinit and s.startswith(".end method"):
                    in_clinit = False
                if in_clinit and not changed and s == "const/4 v0, 0x0":
                    ln = ln.replace("const/4 v0, 0x0", "const/4 v0, 0x1", 1)
                    changed = True
                out.append(ln)
            if changed:
                _a16_overwrite(f4, "".join(out))
                _a16_p("  ✅ ReconcilePackageUtils.smali patched")

    def patch_miui_pms_impl(mi_root: str) -> None:
        f = _a16_find_one(mi_root, "PackageManagerServiceImpl.smali")
        if not f:
            _a16_p("  ⚠️ Không thấy PackageManagerServiceImpl.smali (miui)")
            return
        lines = _a16_read_lines(f)
        out, in_m, changed = [], False, False
        for ln in lines:
            s = ln.strip()
            if s.startswith(".method") and ("verifyIsolationViolation" in s or "canBeUpdate(" in s) and s.endswith("V"):
                in_m = True
                out.append(ln)
                out.append("    .locals 0\n    return-void\n")
                changed = True
                continue
            if in_m and s.startswith(".end method"):
                out.append(ln)
                in_m = False
                continue
            if in_m:
                continue
            out.append(ln)
        if changed:
            _a16_overwrite(f, "".join(out))
            _a16_p("  ✅ PackageManagerServiceImpl.smali (miui) patched")

    _a16_p(f"\n[auto_pack_framework] Đang xử lý Disable Signature Verification {version_label} (smali-only)...")

    fw = os.path.join(work_dir, "Source", "framework_unpacked")
    sv = os.path.join(work_dir, "Source", "services_unpacked")
    mi = os.path.join(work_dir, "Source", "miui_services_unpacked")

    if os.path.isdir(fw):
        patch_packageparser(fw)
        patch_v2_verifier(fw)
        patch_v3_verifier(fw)
        patch_apksignatureverifier(fw)
        patch_apksigningblockutils(fw)
        patch_strictjar(fw)
    else:
        _a16_p("  ⚠️ Thiếu thư mục:", fw)

    if os.path.isdir(sv):
        patch_services(sv)
    else:
        _a16_p("  ⚠️ Thiếu thư mục:", sv)

    if os.path.isdir(mi):
        patch_miui_pms_impl(mi)
    else:
        _a16_p("  ⚠️ Thiếu thư mục:", mi)

    _a16_p(f"\n🎉 Hoàn tất Disable Signature Verification {version_label} (smali-only).")


def disable_signature_verification_a16(work_dir, settings=None) -> None:
    """Disable Signature Verification for Android 16 (smali-only patches)."""
    _disable_signature_verification_common(work_dir, "A16")


def remove_path_force(path: Path) -> bool:
    if not path.exists():
        return True

    def del_rw(target: str) -> None:
        try:
            os.chmod(target, stat.S_IWRITE)
        except OSError:
            pass
        os.remove(target)

    try:
        if path.is_file():
            del_rw(str(path))
        else:
            shutil.rmtree(path, onerror=lambda _, fn, __: del_rw(fn))
    except Exception:
        pass

    if path.exists() and os.name == "nt":
        # Fallback for stubborn Windows paths that remain locked/read-only.
        os.system(f'cmd /c rd /s /q "{path}" >nul 2>nul')

    return not path.exists()


_UNPACKED_DIR_TO_JAR: dict[str, str] = {
    "framework_unpacked": "framework.jar",
    "services_unpacked": "services.jar",
    "miui_framework_unpacked": "miui-framework.jar",
    "miui_services_unpacked": "miui-services.jar",
}
_DEX_OVERFLOW_MARKER = "unsigned short value out of range"
FRAMEWORK_REDIVISION_LIMIT = 55000


def _is_dex_overflow_error(err_text: str) -> bool:
    return _DEX_OVERFLOW_MARKER in (err_text or "").lower()


def _cleanup_all_unpacked_dirs(source_dir: str | Path) -> None:
    src = Path(source_dir)
    for unpacked_name in _UNPACKED_DIR_TO_JAR:
        target = src / unpacked_name
        if target.exists():
            print(f"[redivision] Removing unpacked dir: {unpacked_name}", flush=True)
            if not remove_path_force(target):
                shutil.rmtree(target, ignore_errors=True)


def redivide_framework_jar(
    source_dir: str | Path,
    jar_name: str,
    limit: int = FRAMEWORK_REDIVISION_LIMIT,
) -> Path:
    """Run ``bin/redivision/redivision.jar`` on a staged framework JAR and replace it in place."""
    src = Path(source_dir)
    jar_path = src / jar_name
    if not jar_path.is_file():
        raise FileNotFoundError(f"Overflowed JAR not found for redivision: {jar_path}")

    rediv_jar = Path(cwd_path) / "bin" / "redivision" / "redivision.jar"
    if not rediv_jar.is_file():
        raise FileNotFoundError(f"redivision.jar not found at {rediv_jar}")

    rediv_out = src / f"{jar_path.stem}_redivision{jar_path.suffix}"
    if rediv_out.exists():
        rediv_out.unlink()

    print(
        f"[redivision] Running redivision.jar on {jar_name} (limit={limit}) ...",
        flush=True,
    )
    proc = subprocess.run(
        ["java", "-jar", str(rediv_jar), str(jar_path), str(limit)],
        capture_output=True,
        text=True,
        cwd=str(src),
    )
    if proc.stdout and proc.stdout.strip():
        print(proc.stdout.strip(), flush=True)
    if proc.returncode != 0 or not rediv_out.is_file() or rediv_out.stat().st_size == 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(
            f"redivision.jar failed for {jar_name} (exit={proc.returncode}): {err}"
        )

    os.replace(rediv_out, jar_path)
    print(f"[redivision] Replaced {jar_name} with {rediv_out.name}", flush=True)
    return jar_path


def repack_all_classes(work_dir: str) -> list[str]:
    """Re-assemble each ``smali_classes*`` tree under ``work_dir`` back
    into a DEX file.

    For every ``*_unpacked/smali_classes*`` folder found under
    ``work_dir/Source`` (or ``work_dir`` itself when it already points at
    ``Source/``), invoke ``java -jar smali.jar a <dir> -o <dir>.dex``
    with API level 33. On success the directory is removed so the
    framework dir ends up with just the regenerated ``.dex`` plus any
    non-smali entries that were carried along.

    If ``smali.jar`` reports a DEX 64K overflow (``Unsigned short value out of
    range``), that ``smali_classes*`` folder is skipped so all other classes
    finish repacking, and the parent ``*_unpacked`` folder name is returned in
    the overflow list so ``run_framework_mods`` can run ``redivision.jar`` and
    retry cleanly.
    """

    print(f"\n[repack_all_classes]")
    if not work_dir:
        print('\n[ERROR] work_dir is empty')
        return []

    work_dir = work_dir.rstrip(os.sep)
    source_dir = (
        work_dir
        if os.path.basename(work_dir) == 'Source'
        else os.path.join(work_dir, 'Source')
        if os.path.isdir(os.path.join(work_dir, 'Source'))
        else work_dir
    )

    smali_jar = os.path.join(source_dir, 'smali.jar')
    if not os.path.isfile(smali_jar):
        print(f'\n[ERROR] smali.jar not found at {smali_jar}; '
              'skipping.')
        return []

    unpacked_dirs: list[str] = []
    for base_name in (
        'framework_unpacked',
        'services_unpacked',
        'miui_framework_unpacked',
        'miui_services_unpacked',
    ):
        base_dir = os.path.join(source_dir, base_name)
        if not os.path.isdir(base_dir):
            continue
        for entry in sorted(os.listdir(base_dir)):
            full = os.path.join(base_dir, entry)
            if os.path.isdir(full) and entry.startswith('smali_classes'):
                unpacked_dirs.append(full)

    if not unpacked_dirs:
        print('\n[ERROR] No smali_classes* directories to repack.')
        return []

    def _assemble_one(dir_path: str) -> tuple[str, str | None]:
        parent_name = os.path.basename(os.path.dirname(dir_path))
        output_name = os.path.basename(dir_path).replace('smali_', '', 1) + '.dex'
        output_path = os.path.join(os.path.dirname(dir_path), output_name)
        print(f'[OK] Repacking -> {parent_name}/{output_name}', flush=True)
        result = subprocess.run(
            [
                'java', '-jar', smali_jar, 'a',
                dir_path, '-o', output_path,
                '--api', '33',
            ],
            capture_output=True, text=True,
        )
        if result.returncode != 0 or not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
            err = (result.stderr or result.stdout or '').strip()
            if _is_dex_overflow_error(err):
                if os.path.isfile(output_path):
                    try:
                        os.remove(output_path)
                    except OSError:
                        pass
                jar_label = _UNPACKED_DIR_TO_JAR.get(parent_name, parent_name)
                print(
                    f"[WARN] DEX 64K overflow (Unsigned short value out of range) in "
                    f"{parent_name}/{os.path.basename(dir_path)}; skipping this classes dir "
                    f"and queuing {jar_label} for redivision.jar retry.",
                    flush=True,
                )
                return output_path, parent_name
            raise RuntimeError(f"smali failed for {dir_path} (exit={result.returncode}): {err}")
        if not remove_path_force(pathlib.Path(dir_path)):
            print(f"[WARN] Could not remove {dir_path}", flush=True)
        return output_path, None

    overflowed_dirs: set[str] = set()
    first_fatal: Exception | None = None
    workers = min(4, os.cpu_count() or 2)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_assemble_one, d) for d in unpacked_dirs]
        for fut in as_completed(futs):
            try:
                _out_path, overflow_parent = fut.result()
                if overflow_parent:
                    overflowed_dirs.add(overflow_parent)
            except Exception as exc:
                if first_fatal is None:
                    first_fatal = exc

    if first_fatal is not None:
        raise first_fatal

    return sorted(overflowed_dirs)


def repack_all_jar_files(work_dir: str) -> None:
    """Re-pack every ``*_unpacked/`` folder under ``work_dir`` (or its
    ``Source/`` child) back into the original framework ``.jar``.

    Mirrors ``repack_all_jar_files`` from UsagiBuildRom: each
    ``framework_unpacked`` / ``services_unpacked`` /
    ``miui_framework_unpacked`` / ``miui_services_unpacked`` directory is
    fed through ``jar cfM`` to rebuild the corresponding ``.jar``. The
    helper then removes the unpacked folder so the staged dir is left in
    the same shape as before extraction (jar only).
    """

    print(f"\n[repack_all_jar_files]")
    if not work_dir:
        print('\n[ERROR] work_dir is empty')
        return

    work_dir = work_dir.rstrip(os.sep)
    source_dir = (
        work_dir
        if os.path.basename(work_dir) == 'Source'
        else os.path.join(work_dir, 'Source')
        if os.path.isdir(os.path.join(work_dir, 'Source'))
        else work_dir
    )

    targets = [
        ('framework.jar', os.path.join(source_dir, 'framework_unpacked')),
        ('services.jar', os.path.join(source_dir, 'services_unpacked')),
        ('miui-framework.jar', os.path.join(source_dir, 'miui_framework_unpacked')),
        ('miui-services.jar', os.path.join(source_dir, 'miui_services_unpacked')),
    ]

    found_any = False
    for jar_name, dir_path in targets:
        if not os.path.isdir(dir_path):
            continue
        found_any = True
        jar_path = os.path.join(source_dir, jar_name)
        print(f'[OK] Repacking -> {jar_name}', flush=True)
        result = subprocess.run(
            ['jar', 'cfM', jar_path, '-C', dir_path, '.'],
            capture_output=True, text=True,
        )
        if result.returncode != 0 or not os.path.isfile(jar_path) or os.path.getsize(jar_path) == 0:
            err = (result.stderr or result.stdout or '').strip()
            raise RuntimeError(f"jar cfM failed for {jar_name} (exit={result.returncode}): {err}")
        if not remove_path_force(pathlib.Path(dir_path)):
            print(f"[WARN] Could not remove {dir_path}", flush=True)

    if not found_any:
        print('\n[ERROR] No *_unpacked directories to repack.')


def restore_repacked_jars_to_project(project_dir: str, work_dir: str | None = None) -> None:
    """Copy the freshly repacked framework jars back into the right
    partition folders of ``project_dir`` and clean up the temp artefacts.

    Mirrors ``restore_repacked_jars_to_project`` from UsagiBuildRom: each
    ``<work_dir>/framework.jar``, ``services.jar``, ``miui-framework.jar``
    and ``miui-services.jar`` is copied back into its original
    ``<partition>/framework/<jar>`` location, then removed from the staging
    area. The optional ``baksmali.jar``, ``smali.jar`` and
    ``DexRedivision.txt`` dropped alongside are also removed.

    Resolution rules for the destination (same as UsagiBuildRom):

      * ``framework.jar`` -> ``system/framework/framework.jar``
      * ``services.jar`` -> ``system/framework/services.jar``
      * ``miui-framework.jar`` -> ``system_ext/framework/miui-framework.jar``
      * ``miui-services.jar`` -> ``system_ext/framework/miui-services.jar``

    The destination partition root may live either directly under
    ``project_dir/<partition>`` or one level deeper at
    ``<root>/<partition>/<partition>``. The helper probes both
    ``project_dir`` and its parent (so the same call works for callers
    that pass the project root directly or the ``Source/`` sub-tree).
    """
    print(f"\n[restore_repacked_jars_to_project]")
    if not project_dir:
        print('\n[ERROR] project_dir is empty')
        return
    if not work_dir:
        work_dir = project_dir

    project_dir = project_dir.rstrip(os.sep)
    work_dir = work_dir.rstrip(os.sep)

    # The caller passes the directory that contains the freshly repacked
    # ``*_unpacked`` folders and the resulting ``framework.jar`` /
    # ``services.jar`` / ``miui-*.jar`` files. In MIO-KITCHEN that's the
    # project root, which depending on ``project_struct`` is either:
    #   * ``<rom>/<project>``            (single layout), where the
    #     partition roots are at ``<project>/system``, ``<project>/system_ext``.
    #   * ``<rom>/<project>/Source``      (split layout), where the
    #     partition roots are at ``<Source>/system``, ``<Source>/system_ext``.
    # UsagiBuildRom's resolver only checks ``project_dir/<partition>`` and
    # the nested ``project_dir/<partition>/<partition>``. We extend that
    # by also probing the parent of ``project_dir`` so the same call
    # site works whether the caller hands in the ROM root or the
    # ``Source/`` sub-tree.
    project_roots = [project_dir]
    parent = os.path.dirname(project_dir)
    if parent and parent != project_dir:
        project_roots.append(parent)

    def _resolve_partition_root(partition: str) -> str | None:
        for base in project_roots:
            direct = os.path.join(base, partition)
            nested = os.path.join(direct, partition)
            if os.path.isdir(nested):
                return nested
            if os.path.isdir(direct):
                return direct
        return None

    def _resolve_partition_file(partition: str, *parts: str) -> str | None:
        root = _resolve_partition_root(partition)
        if root is None:
            return None
        return os.path.join(root, *parts)

    tasks = [
        ('framework.jar',      _resolve_partition_file('system',     'framework', 'framework.jar')),
        ('services.jar',      _resolve_partition_file('system',     'framework', 'services.jar')),
        ('miui-framework.jar', _resolve_partition_file('system_ext', 'framework', 'miui-framework.jar')),
        ('miui-services.jar',  _resolve_partition_file('system_ext', 'framework', 'miui-services.jar')),
    ]

    # Locate the freshly repacked jar. ``repack_all_jar_files`` writes
    # the jar at ``<source>/<jar>`` where ``source`` is either ``work_dir``
    # itself (when the caller already points at ``Source/``) or
    # ``work_dir/Source`` (when the caller hands in the ROM root). Try
    # both so this helper doesn't depend on which the caller picked.
    print('\n[OK] Restoring repacked jars into project...')

    for label, dst in tasks:
        candidates = [
            os.path.join(work_dir, label),
            os.path.join(work_dir, 'Source', label),
        ]
        src = next((p for p in candidates if os.path.isfile(p)), None)
        if src is None:
            tail = '' if candidates[0] == candidates[1] else f' or {candidates[1]}'
            print(f'\n[ERROR] Skip {label}: '
                  f'not found at {candidates[0]}{tail}')
            continue
        try:
            if dst is None:
                print(f'\n[ERROR] Skip {label}: '
                      'partition target not found in project')
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            # Pretty-print restored path relative to the project root so
            # the log doesn't repeat the long ``.../Source/`` prefix.
            try:
                shown_dst = os.path.relpath(dst, project_dir)
            except (ValueError, OSError):
                shown_dst = os.path.basename(dst)
            print(f'\n[OK] Restored {label} -> {shown_dst}')
            try:
                os.remove(src)
                # Pretty-print the removed path relative to the project root so
                # the log stays one-liner instead of repeating the long
                # ``Downloads/UR-SOURCE/.../Source/`` prefix on every jar.
                try:
                    shown = os.path.relpath(src, project_dir)
                except (ValueError, OSError):
                    shown = os.path.basename(src)
                print(f'\n[OK] Removed staging file: {shown}')
            except OSError as exc:
                print(f'\n[ERROR] Could not remove {src}: {exc}')
        except Exception as exc:
            print(f'\n[ERROR] Failed to restore {label} '
                  f'to {dst}: {exc}')

    for extra_file in ('baksmali.jar', 'smali.jar'):
        extra_path = os.path.join(work_dir, extra_file)
        if not os.path.exists(extra_path):
            continue
        try:
            os.remove(extra_path)
            print(f'\n[OK] Removed temp file: {extra_path}')
        except OSError as exc:
            print(f'\n[ERROR] Could not remove {extra_path}: {exc}')

    # In UsagiBuildRom the script also scrubs any straggling jars left at the
    # project root from prior runs. Mirror that cleanup: when work_dir differs
    # from project_dir, drop stray ``*services.jar``/``*framework.jar`` files
    # sitting directly inside project_dir.
    if os.path.normpath(work_dir) != os.path.normpath(project_dir):
        for root_jar in ('framework.jar', 'services.jar',
                         'miui-framework.jar', 'miui-services.jar'):
            root_path = os.path.join(project_dir, root_jar)
            if not os.path.exists(root_path):
                continue
            try:
                os.remove(root_path)
                print(f'\n[OK] Removed stray jar: {root_path}')
            except OSError as exc:
                print(f'\n[ERROR] Could not remove {root_path}: {exc}')

    # ``repack_all_jar_files`` sometimes writes the repacked jars into a
    # nested ``Source/Source/`` sub-folder (e.g. when the caller hands in
    # the ROM root). After all jars have been restored into the proper
    # partition roots, drop that staging folder entirely.
    for source_dir in (
        os.path.join(project_dir, 'Source'),
        os.path.join(os.path.dirname(project_dir), 'Source'),
    ):
        nested = os.path.join(source_dir, 'Source')
        if not os.path.isdir(nested):
            continue
        try:
            shutil.rmtree(nested)
            print(f'\n[OK] Removed staging folder: {nested}')
        except OSError as exc:
            print(f'\n[ERROR] Could not remove {nested}: {exc}')


def move_framework_jars_to_cwd(work_dir: str) -> bool:
    """Stage the smali/baksmali tooling + framework jars required by the
    "Auto Pack Framework" toggles.

    Steps:
      1. Copy ``smali.jar`` and ``baksmali.jar`` from
         ``<repo>/bin/apktool/`` into the project's ``Source/`` folder so
         downstream patching commands can invoke them locally.
      2. Locate ``framework.jar``, ``services.jar``, ``miui-framework.jar``
         and ``miui-services.jar`` inside ``Source`` (using the
         os.walk helper) and copy them next to the smali tooling.

    ``work_dir`` is whatever the caller passes in - in the OTA flow it is
    already ``project_manger.current_work_path()``, which (when
    ``project_struct != 'single'``) is the ``Source/`` folder itself. We
    therefore normalise the input: if the last path segment is ``Source``
    we drop it, otherwise we treat ``work_dir`` as the project root and
    use ``<work_dir>/Source`` as the destination. This keeps the helper
    usable from both call sites (Source-aware callers and bare project
    roots).

    Returns True when every file ended up in the destination; False (with
    a log entry) otherwise so the caller can decide whether to abort.
    """
    if not work_dir:
        return False
    work_dir = work_dir.rstrip(os.sep)
    if os.path.basename(work_dir) == 'Source':
        target = work_dir
    else:
        target = os.path.join(work_dir, 'Source')
    try:
        os.makedirs(target, exist_ok=True)
    except (OSError, PermissionError) as exc:
        print(f'[auto_pack_framework] Cannot create {target}: {exc}')
        return False

    # Self-heal: an older revision of this helper used ``target = Source/Source``
    # when ``work_dir`` was already the ``Source/`` folder. If we detect that
    # nested artefact, drop it so re-runs converge on a single ``Source/``
    # layout. Only delete a directory named exactly ``Source`` directly inside
    # ``target`` to avoid nuking any user data.
    nested_source = os.path.join(target, 'Source')
    if os.path.isdir(nested_source) and nested_source != target:
        print(f'[auto_pack_framework] Removing stale nested {nested_source}')
        try:
            shutil.rmtree(nested_source, ignore_errors=True)
        except Exception as exc:
            print(f'[auto_pack_framework] Could not remove {nested_source}: {exc}')

    apktool_dir = os.path.join(cwd_path, 'bin', 'apktool')
    ok = True

    for jar in _AUTO_PACK_FRAMEWORK_JARS:
        src = os.path.join(apktool_dir, jar)
        dst = os.path.join(target, jar)
        if not os.path.isfile(src):
            print(f'[auto_pack_framework] Missing {src} - skipping copy')
            ok = False
            continue
        try:
            shutil.copyfile(src, dst)
        except (OSError, PermissionError) as exc:
            print(f'[auto_pack_framework] Copy {src} -> {dst} failed: {exc}')
            ok = False

    for jar in _AUTO_PACK_FRAMEWORK_TARGET_JARS:
        dst_jar = os.path.join(target, jar)
        if os.path.isfile(dst_jar):
            continue
        # Search the project tree (everything under ``work_dir``) so the
        # caller doesn't have to know whether the jars live in ``Source``,
        # ``system/framework`` or anywhere else extracted by payload.bin.
        found = _tk_find_first_by_name(work_dir, jar)
        if not found:
            print(f'[auto_pack_framework] {jar} not found under {work_dir}')
            ok = False
            continue
        try:
            shutil.copyfile(found, dst_jar)
        except (OSError, PermissionError) as exc:
            print(f'[auto_pack_framework] Copy {found} -> {dst_jar} failed: {exc}')
            ok = False

    return ok


def unpack_framework_jars_and_classes(work_dir=None):
    """Unpack the four framework jars shipped under ``work_dir/Source`` and
    decompile every embedded DEX to smali.

    Ported from UsagiBuildRom.py:6183 (the ``unpack_framework_jars_and_classes``
    helper) so MIO-KITCHEN can run the same workflow inside the OTA zip auto
    pack flow.

    Behaviour:
      1. Locate ``baksmali.jar`` (placed earlier by
         :func:`move_framework_jars_to_cwd`) inside ``<work_dir>/Source``.
         If missing the helper still extracts each JAR but skips the
         DEX -> smali step.
      2. For each of the four framework jars, extract its entries into a
         sibling ``<name>_unpacked/`` folder.
      3. For every ``*.dex`` inside the unpacked folder, run
         ``java -jar baksmali.jar d <dex> -o smali_<stem>``.

    ``work_dir`` defaults to the OTA project root (``current_work_path()``).
    Returns the number of jars that were unpacked so the caller can log it.
    """
    if not work_dir:
        try:
            work_dir = project_manger.current_work_path()
        except Exception:
            return 0
    work_dir = work_dir.rstrip(os.sep)
    # ``work_dir`` may already be the ``Source/`` folder (the default in
    # MIO-KITCHEN when ``project_struct != 'single'``) or the project
    # root in the single-project layout. Normalise to ``Source/`` so the
    # rest of the helper can treat ``source_dir`` as the canonical home
    # for the staged jars.
    source_dir = work_dir if os.path.basename(work_dir) == 'Source' else (
        os.path.join(work_dir, 'Source')
        if os.path.isdir(os.path.join(work_dir, 'Source'))
        else work_dir
    )

    baksmali_jar = os.path.join(source_dir, 'baksmali.jar')
    has_baksmali = os.path.isfile(baksmali_jar)
    if not has_baksmali:
        print('[auto_pack_framework] baksmali.jar not found - '
              'will only extract JARs without decompiling DEX -> smali.')

    jar_to_unpack_dir = {
        'framework.jar': 'framework_unpacked',
        'services.jar': 'services_unpacked',
        'miui-framework.jar': 'miui_framework_unpacked',
        'miui-services.jar': 'miui_services_unpacked',
    }

    unpacked_count = 0
    for jar_name, out_dir_name in jar_to_unpack_dir.items():
        jar_path = os.path.join(source_dir, jar_name)
        if not os.path.isfile(jar_path):
            continue

        out_dir = os.path.join(source_dir, out_dir_name)
        print(f'[auto_pack_framework] Unpacking {jar_name} -> {out_dir_name} ...')
        try:
            if os.path.exists(out_dir):
                shutil.rmtree(out_dir, ignore_errors=True)
            os.makedirs(out_dir, exist_ok=True)
            with zipfile.ZipFile(jar_path, 'r') as zf:
                zf.extractall(out_dir)
            print(f'[auto_pack_framework]     Extracted: {jar_name}')
            unpacked_count += 1
        except Exception as exc:
            print(f'[auto_pack_framework]     Failed to extract {jar_name}: {exc}')
            continue

        dex_files = sorted(
            os.path.join(root, f)
            for root, _dirs, files in os.walk(out_dir)
            for f in files if f.endswith('.dex')
        )
        if not dex_files:
            print('[auto_pack_framework]     No DEX files found inside the JAR')
            continue
        print(f'[auto_pack_framework]     Found {len(dex_files)} DEX file(s)')
        if not has_baksmali:
            continue

        def _decompile_one(dex_path: str) -> str:
            dex_stem = os.path.splitext(os.path.basename(dex_path))[0]
            smali_out = os.path.join(out_dir, f'smali_{dex_stem}')
            if os.path.exists(smali_out):
                shutil.rmtree(smali_out, ignore_errors=True)
            os.makedirs(smali_out, exist_ok=True)
            proc = subprocess.run(
                ['java', '-jar', baksmali_jar, 'd', dex_path, '-o', smali_out],
                capture_output=True, text=True,
            )
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or '').strip()
                raise RuntimeError(
                    f"baksmali failed on {jar_name}/{os.path.basename(dex_path)} "
                    f"(exit={proc.returncode}): {err}"
                )
            print(f'[auto_pack_framework]     Decompiled {jar_name}/{os.path.basename(dex_path)} -> smali_{dex_stem}', flush=True)
            return smali_out

        workers = min(4, os.cpu_count() or 2)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_decompile_one, dp) for dp in dex_files]
            for fut in as_completed(futs):
                fut.result()

    return unpacked_count


def disable_signature_verification_a15(work_dir, settings=None) -> None:
    """Disable Signature Verification for Android 15 (smali-only patches)."""
    _disable_signature_verification_common(work_dir, "A15")

def disable_signature_verification_a14(work_dir, settings=None) -> None:
    """Disable Signature Verification for Android 14 (smali-only patches)."""
    _disable_signature_verification_common(work_dir, "A15")


# ---------------------------------------------------------------------------
# Headless Orchestrator & Linux Path Helpers
# ---------------------------------------------------------------------------

FRAMEWORK_MOD_KEYS: tuple[str, ...] = (
    "disable_signature_verification",
    "disable_flag_secure",
    "fix_theme_reset",
    "fix_notification",
    "enable_floating_window_all_app",
    "increase_number_of_floating_windows",
    "wukong_toolbox",
    "enhanced_keyboard",
    "dark_app_mode",
    "enable_cts",
    "disable_thermal_brightness",
    "allow_apk_downgrade",
)

FRAMEWORK_MOD_HANDLERS: dict[str, str] = {
    "disable_signature_verification": "_handle_disable_signature_verification",
    "disable_flag_secure": "_handle_disable_flag_secure",
    "fix_theme_reset": "_handle_fix_theme_reset",
    "fix_notification": "_handle_fix_notification",
    "enable_floating_window_all_app": "_handle_enable_floating_window_all_app",
    "increase_number_of_floating_windows": "_handle_increase_number_of_floating_windows",
    "wukong_toolbox": "_handle_wukong_toolbox",
    "enhanced_keyboard": "_handle_enhanced_keyboard",
    "dark_app_mode": "_handle_dark_app_mode",
    "enable_cts": "_handle_enable_cts",
    "disable_thermal_brightness": "_handle_disable_thermal_brightness",
    "allow_apk_downgrade": "_handle_allow_apk_downgrade",
}


def _resolve_system_ext_dest(work_dir: str) -> str:
    """Resolve the unpacked ``system_ext`` partition root under ``<work_dir>/Source``."""
    base = work_dir.rstrip("/\\")
    source_dir = base if os.path.basename(base) == "Source" else (
        os.path.join(base, "Source")
        if os.path.isdir(os.path.join(base, "Source"))
        else base
    )
    direct = os.path.join(source_dir, "system_ext")
    nested = os.path.join(direct, "system_ext")
    if os.path.isdir(nested):
        return nested
    return direct


def ensure_framework_build_props(source_dir: str | Path, enabled_keys: list[str]) -> None:
    """Ensure essential build.prop keys required by framework mods are present.

    * ``wukong_toolbox`` adds priv-apps (UR_manager / HyperURExt) into ``system_ext``:
      relax ``ro.control_privapp_permissions=enforce`` -> ``log`` across ``build.prop``
      files and append ``ro.control_privapp_permissions=`` if unset so SystemConfig
      never bootloops on priv-app allowlist mismatches.
    * ``fix_notification`` rewrites ``ro.product.mod_device`` -> ``ro.product.ur_device``:
      ensure ``ro.product.ur_device=ur_global`` is set in ``system/build.prop``.
    """
    src = Path(source_dir)
    if not src.is_dir():
        return

    sys_prop_candidates = [
        src / "system" / "system" / "build.prop",
        src / "system" / "build.prop",
    ]
    sys_prop = next((p for p in sys_prop_candidates if p.is_file()), None)

    if "wukong_toolbox" in enabled_keys:
        rewritten = 0
        for root, _dirs, files in os.walk(src):
            if "build.prop" not in files:
                continue
            bp = Path(root) / "build.prop"
            try:
                text = bp.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            new_text = re.sub(
                r"(?m)^ro\.control_privapp_permissions=enforce\s*$",
                "ro.control_privapp_permissions=log",
                text,
            )
            if new_text != text:
                bp.write_text(new_text, encoding="utf-8", newline="\n")
                rewritten += 1
        if rewritten:
            print(f"[framework_mods] Relaxed ro.control_privapp_permissions=enforce -> log in {rewritten} build.prop file(s)", flush=True)
        elif sys_prop is not None:
            text = sys_prop.read_text(encoding="utf-8", errors="ignore")
            if "ro.control_privapp_permissions=" not in text:
                if text and not text.endswith("\n"):
                    text += "\n"
                text += "ro.control_privapp_permissions=\n"
                sys_prop.write_text(text, encoding="utf-8", newline="\n")
                print(f"[framework_mods] Added ro.control_privapp_permissions= to {sys_prop}", flush=True)

    if "fix_notification" in enabled_keys and sys_prop is not None:
        text = sys_prop.read_text(encoding="utf-8", errors="ignore")
        if "ro.product.ur_device=" not in text:
            if text and not text.endswith("\n"):
                text += "\n"
            text += "ro.product.ur_device=ur_global\n"
            sys_prop.write_text(text, encoding="utf-8", newline="\n")
            print(f"[framework_mods] Added ro.product.ur_device=ur_global to {sys_prop}", flush=True)


class _SettingsStub:
    """Lightweight settings stub mirroring UR-SOURCE's ``settings.<key> == '1'``."""

    def __init__(self, enabled_keys: list[str]) -> None:
        enabled_set = set(enabled_keys)
        for key in FRAMEWORK_MOD_KEYS:
            setattr(self, key, "1" if key in enabled_set else "0")


def run_framework_mods(project_dir: str | Path, enabled_keys: list[str]) -> list[str]:
    """Run UR-SOURCE's framework mod chain headless on ``<project_dir>``.

    Expects unpacked partitions inside ``<project_dir>/Source/`` (e.g.
    ``Source/system/system/framework/`` and ``Source/system_ext/framework/``).
    Returns the ordered list of mod keys executed.
    """
    ordered_keys = [k for k in FRAMEWORK_MOD_KEYS if k in set(enabled_keys)]
    if not ordered_keys:
        print("[SKIP] No framework mods enabled.", flush=True)
        return []

    proj_str = str(Path(project_dir).resolve())
    source_dir = Path(proj_str) / "Source"
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Source directory not found: {source_dir}")

    print(f"\n[STAGE 4.5] Applying {len(ordered_keys)} UR-SOURCE framework mod(s)...", flush=True)
    print(f"[INFO] Enabled framework mods: {', '.join(ordered_keys)}", flush=True)

    move_framework_jars_to_cwd(proj_str)
    staged_core = [
        j for j in ("framework.jar", "services.jar")
        if (source_dir / j).is_file()
    ]
    if not staged_core:
        raise RuntimeError(f"Neither framework.jar nor services.jar was staged in {source_dir}")

    settings_stub = _SettingsStub(ordered_keys)

    def _apply_mods_and_repack() -> tuple[list[str], list[str]]:
        unpacked = unpack_framework_jars_and_classes(proj_str)
        if unpacked == 0:
            raise RuntimeError(f"No framework JARs were unpacked in {source_dir}")

        pass_applied: list[str] = []
        for key in ordered_keys:
            handler_name = FRAMEWORK_MOD_HANDLERS.get(key)
            handler = globals().get(handler_name) if handler_name else None
            if handler is None:
                print(f"[WARN] Framework handler not found for {key}; skipping.", flush=True)
                continue
            print(f"\n--- Running framework mod: {key} ---", flush=True)
            handler(proj_str, settings_stub)
            pass_applied.append(key)

        ensure_framework_build_props(source_dir, ordered_keys)
        overflowed = repack_all_classes(proj_str)
        return pass_applied, overflowed

    applied, overflowed = _apply_mods_and_repack()
    if overflowed:
        overflow_jars = [_UNPACKED_DIR_TO_JAR[d] for d in overflowed if d in _UNPACKED_DIR_TO_JAR]
        print(
            f"\n[redivision] DEX overflow detected in {', '.join(overflow_jars)}. "
            "Cleaning all *_unpacked directories, running redivision.jar, and retrying framework mods...",
            flush=True,
        )
        _cleanup_all_unpacked_dirs(source_dir)
        for jar_name in overflow_jars:
            redivide_framework_jar(source_dir, jar_name)

        applied, overflowed_retry = _apply_mods_and_repack()
        if overflowed_retry:
            still_bad = [_UNPACKED_DIR_TO_JAR.get(d, d) for d in overflowed_retry]
            raise RuntimeError(
                f"DEX 64K overflow persisted even after redivision.jar for: {', '.join(still_bad)}"
            )

    repack_all_jar_files(proj_str)
    restore_repacked_jars_to_project(str(source_dir), str(source_dir))

    print("\n=== Framework Mod Summary ===", flush=True)
    print(f"Applied ({len(applied)}): {', '.join(applied)}", flush=True)
    print("=============================\n", flush=True)
    return applied


