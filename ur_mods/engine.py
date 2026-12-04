# -*- coding: utf-8 -*-
"""Headless UR-SOURCE mod engine extracted from UR-SOURCE/src/tkui/tool.py.

Provides pure-Python/Java (smali, baksmali, APKEditor, redivision) ROM
patching without Tkinter, GUI, or Windows-only runtime dependencies.
"""
from __future__ import annotations

import configparser
import glob
import logging
import os
import os.path
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path
from shutil import rmtree

cwd_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _HeadlessLang:
    def __getattr__(self, name: str) -> str:
        if name == 'warn1':
            return 'No project directory configured.'
        if name == 'warn11':
            return 'Warning: {}'
        return name


class _HeadlessWin:
    def message_pop(self, msg, *args, **kwargs) -> None:
        print(f"[UR-MOD] {msg}")


class _HeadlessProjectManager:
    def __init__(self) -> None:
        self._work_path = ''

    def set_work_path(self, path: str) -> None:
        self._work_path = os.path.abspath(path) if path else ''

    def exist(self) -> bool:
        return bool(self._work_path and os.path.isdir(self._work_path))

    def current_work_path(self) -> str:
        return self._work_path


class _HeadlessSettings:
    def __init__(self, ini_path: str | None = None) -> None:
        self._data: dict[str, str] = {}
        if ini_path and os.path.isfile(ini_path):
            self.load_ini(ini_path)

    def load_ini(self, ini_path: str) -> None:
        cp = configparser.ConfigParser(interpolation=None)
        cp.optionxform = str
        cp.read(ini_path, encoding='utf-8')
        if cp.has_section('setting'):
            for k, v in cp.items('setting'):
                self._data[k] = str(v).strip()

    def set_value(self, key: str, value) -> None:
        self._data[key] = str(value)

    def __getattr__(self, name: str) -> str:
        if name.startswith('_'):
            raise AttributeError(name)
        return self._data.get(name, '0')

    def snapshot(self) -> dict[str, str]:
        return dict(self._data)


lang = _HeadlessLang()
win = _HeadlessWin()
project_manger = _HeadlessProjectManager()
settings = _HeadlessSettings(os.path.join(cwd_path, 'bin', 'setting.ini'))

filedialog = None
JsonEdit = None


def animation(fn):
    return fn


def call(cmd, out=True):
    return subprocess.run(
        cmd,
        stdout=None if out else subprocess.DEVNULL,
        stderr=None if out else subprocess.DEVNULL,
        check=False,
    ).returncode


def rmdir(path: str, quiet: bool = False) -> None:
    if path and os.path.exists(path):
        shutil.rmtree(path, ignore_errors=True)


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


def _write_ur_info_rom(project_dir):
    """Write ROM info summary to ``<project_dir>/HyperUR_firmware.txt``.

    Searches for ``build.prop`` files under ``project_dir``, extracts device
    info (brand, device, model, marketname, MI version, Android release),
    and writes the data to ``HyperUR_firmware.txt``.
    
    When ``project_dir`` points to a ``Source/`` subdirectory, the file is
    written to the parent directory instead so it survives cleanup operations.
    """
    if not project_dir or not os.path.isdir(project_dir):
        print(f"[UR_INFO_ROM] project_dir invalid: {project_dir!r}")
        return False

    # Collect build.prop data using the existing aggregation function
    aggregated = _collect_build_prop(project_dir)
    if not aggregated:
        print("[UR_INFO_ROM] No build.prop data found")
        return False

    # Extract specific values
    brand = aggregated.get("ro.product.odm.brand")
    device = aggregated.get("ro.product.odm.device")
    model = aggregated.get("ro.product.odm.model")
    marketname = aggregated.get("ro.product.odm.marketname")
    mi_incremental = aggregated.get("ro.mi.os.version.incremental")
    android_release = aggregated.get("ro.system.build.version.release")

    # Log ROM info
    print("[UR_INFO_ROM] Thong tin ROM:")
    if brand:
        print(f"    Hang: {brand}")
    if device:
        print(f"    Thiet bi: {device}")
    if model:
        print(f"    Ma may: {model}")
    if marketname:
        print(f"    Ten may: {marketname}")
    if mi_incremental:
        print(f"    Phien ban MI: {mi_incremental}")
    if android_release:
        print(f"    Phien ban Android: {android_release}")

    # Determine output directory: if project_dir ends with 'Source', write to parent
    output_dir = project_dir
    if project_dir.rstrip('/\\').endswith('Source'):
        output_dir = os.path.dirname(project_dir.rstrip('/\\'))
        print(f"[UR_INFO_ROM] Detected Source/ subdirectory, writing to parent: {output_dir}")

    # Write to HyperUR_firmware.txt in output directory
    try:
        firmware_info_path = os.path.join(output_dir, "HyperUR_firmware.txt")
        with open(firmware_info_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"Codename={device or ''}\n")
            f.write(f"Device name={marketname or ''}\n")
            f.write(f"MI version={mi_incremental or ''}\n")
            f.write(f"Android release={android_release or ''}\n")
        print(f"[UR_INFO_ROM] Da ghi thong tin firmware: {firmware_info_path}")
        return True
    except Exception as exc:
        print(f"[UR_INFO_ROM] Loi khi ghi HyperUR_firmware.txt: {exc}")
        return False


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

# Relative class paths taken from patch_powerkeeper in bin/patcher.sh
_UR_POWERKEEPER_CLASSES = (
    "com/miui/powerkeeper/batterylife/BatteryLifeChecker.smali",
    "com/miui/powerkeeper/batterylife/ProcCpuinfoManager.smali",
    "com/miui/powerkeeper/batterylife/ProcCpuTimeInStateManager.smali",
    "com/miui/powerkeeper/batterylife/ProcScreenPowerManager.smali",
    "com/miui/powerkeeper/cloudcontrol/CloudUpdateHideMode.smali",
    "com/miui/powerkeeper/cloudcontrol/CloudUpdateReceiver.smali",
    "com/miui/powerkeeper/cloudcontrol/LocalUpdateUtils.smali",
    "com/miui/powerkeeper/controller/DeviceIdleController$1.smali",
    "com/miui/powerkeeper/controller/DeviceIdleController$2.smali",
    "com/miui/powerkeeper/customerpower/CustomerPowerCheck.smali",
    "com/miui/powerkeeper/dfs/UsageAppTracker.smali",
    "com/miui/powerkeeper/feedbackcontrol/ThermalLogUploader.smali",
    "com/miui/powerkeeper/feedbackcontrol/ThermalManager.smali",
    "com/miui/powerkeeper/millet/MilletConfig.smali",
    "com/miui/powerkeeper/perfengine/PeGameController.smali",
    "com/miui/powerkeeper/powerchecker/PowerCheckerCloudPolicy.smali",
    "com/miui/powerkeeper/statemachine/DebugLabelSetting.smali",
    "com/miui/powerkeeper/statemachine/DisplayFrameSetting.smali",
    "com/miui/powerkeeper/statemachine/PadSleepModeController.smali",
    "com/miui/powerkeeper/statemachine/PadSleepModeController$SleepHandler.smali",
    "com/miui/powerkeeper/statemachine/PhoneSleepModeController.smali",
    "com/miui/powerkeeper/statemachine/PhoneSleepModeController$SleepHandler.smali",
    "com/miui/powerkeeper/statemachine/ThermalIECHandler.smali",
    "com/miui/powerkeeper/thermalcollector/event/BaseEvent.smali",
    "com/miui/powerkeeper/tracker/TrackerManager$PrivacyPolicy.smali",
    "com/miui/powerkeeper/unionpower/powerseg/PSUtils.smali",
    "com/miui/powerkeeper/unionpower/utils/UnionPowerConfig.smali",
    "com/miui/powerkeeper/utils/ExtraVideoScenarioUtils.smali",
    "com/miui/powerkeeper/utils/GmsObserver.smali",
    "com/miui/powerkeeper/utils/Utils.smali",
    "com/miui/powerkeeper/PowerKeeperApplication.smali",
    "com/ot/pubsub/util/m.smali",
    "com/xiaomi/channel/commonutils/android/MIUIUtils.smali",
    "com/xiaomi/channel/commonutils/network/Network.smali",
    "com/xiaomi/onetrack/util/DeviceUtil.smali",
    "com/xiaomi/onetrack/util/q.smali",
    "com/xiaomi/onetrack/util/x.smali",
    "com/xiaomi/push/service/XMPushService.smali",
    "e/e.smali",
    "f/c.smali",
    "miui/payment/PaymentManager.smali",
    "miui/provider/ExtraNetwork.smali",
    "miui/theme/ThemeManagerHelper.smali",
    "miui/yellowpage/HostManager.smali",
    "miui/yellowpage/YellowPageUtils.smali",
    "q/o.smali",
    "x/j.smali",
    "o/d.smali",
    "v/j.smali",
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


def _handle_fix_notification_powerkeeper(work_dir, settings=None):
    """Port of patch_powerkeeper (bin/patcher.sh) for PowerKeeper.apk.

    Routed by :data:`_powerkeeper_handlers` after
    :func:`export_and_decompile_powerkeeper` has decompiled PowerKeeper.apk
    into ``<work_dir>/PowerKeeper_apk_src`` (APKEditor layout:
    ``smali/classes*/...``).

    * Patches the PowerKeeper class list (IS_INTERNATIONAL_BUILD -> IS_UR_BUILD,
      mod_device -> ur_device, "CN" -> "UR").
    * Copies ``bin/notification/Build.smali`` into
      ``smali/classes/miui/hyperur/`` so ``Lmiui/hyperur/Build;`` resolves.
    """
    print("\n[fix_notification_powerkeeper]")

    if _ur_resolve_build_smali_src() is None:
        print("\n[ERROR] fix_notification_powerkeeper: không tìm thấy bin/notification/Build.smali - hủy patch")
        return

    apk_src_dir = os.path.join(work_dir, "PowerKeeper_apk_src")
    smali_root = os.path.join(apk_src_dir, "smali")
    if not os.path.isdir(smali_root):
        print(
            f"\n[ERROR] Không tìm thấy thư mục source {smali_root}. "
            f"Hãy chạy export + decompile PowerKeeper trước"
        )
        return

    label = "PowerKeeper"
    dex_dirs = _ur_dex_dirs(smali_root, "classes*")
    if not dex_dirs:
        print(f"\n[WARN] {label}: không tìm thấy thư mục classes* trong {smali_root}")
        return
    total_files, total_lines = _ur_patch_smali_tree(dex_dirs, _UR_POWERKEEPER_CLASSES, label)
    _ur_copy_build_smali(dex_dirs[0], label)

    print(f"\n[OK] Done. Files: {total_files}, IS_INTERNATIONAL_BUILD refs: {total_lines}")


# Relative class paths taken from patch_systemui in bin/patcher.sh
_UR_SYSTEMUI_CLASSES = (
    "com/android/systemui/statusbar/notification/utils/NotificationUtil.smali",
    "com/android/systemui/MiuiOperatorCustomizedPolicy.smali",
    "com/miui/systemui/notification/MiuiBaseNotifUtil.smali",
    "com/miui/systemui/notification/NotificationSettingsManager.smali",
    "com/android/systemui/statusbar/policy/MiuiCarrierTextController.smali",
    "com/android/systemui/statusbar/pipeline/mobile/ui/viewmodel/"
    "MiuiCellularIconVM$special$$inlined$combine$1$3.smali",
    "com/android/systemui/statusbar/pipeline/mobile/ui/binder/"
    "MiuiMobileIconBinder$bind$1$1$10.smali",
    "com/android/systemui/statusbar/pipeline/mobile/ui/binder/"
    "MiuiMobileIconBinder$bind$1$1.smali",
)


def _handle_fix_notification_systemui(work_dir, settings=None):
    """Port of patch_systemui (bin/patcher.sh) for MiuiSystemUI.apk.

    Routed by :data:`_systemui_handlers` after
    :func:`export_and_decompile_miui_systemui` has decompiled MiuiSystemUI.apk
    into ``<work_dir>/MiuiSystemUI_apk_src`` (APKEditor layout:
    ``smali/classes*/...``).

    * Rewrites IS_INTERNATIONAL_BUILD reads (``Lmiui/os/Build;`` and
      ``Lcom/miui/utils/configs/MiuiConfigs;``) to
      ``Lmiui/hyperur/Build;->IS_UR_BUILD``.
    * Copies ``bin/notification/Build.smali`` into
      ``smali/classes/miui/hyperur/`` so ``Lmiui/hyperur/Build;`` resolves
      even when miui-framework is not patched.
    """
    print("\n[fix_notification_systemui]")

    if _ur_resolve_build_smali_src() is None:
        print("\n[ERROR] fix_notification_systemui: không tìm thấy bin/notification/Build.smali - hủy patch")
        return

    apk_src_dir = os.path.join(work_dir, "MiuiSystemUI_apk_src")
    smali_root = os.path.join(apk_src_dir, "smali")
    if not os.path.isdir(smali_root):
        print(
            f"\n[ERROR] Không tìm thấy thư mục source {smali_root}. "
            f"Hãy chạy export + decompile MiuiSystemUI trước"
        )
        return

    label = "SystemUI"
    dex_dirs = _ur_dex_dirs(smali_root, "classes*")
    if not dex_dirs:
        print(f"\n[WARN] {label}: không tìm thấy thư mục classes* trong {smali_root}")
        return
    total_files, total_lines = _ur_patch_smali_tree(
        dex_dirs, _UR_SYSTEMUI_CLASSES, label, patch_fn=_ur_patch_systemui_smali_file
    )
    _ur_copy_build_smali(dex_dirs[0], label)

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


# ============================================================================
# Auto Debloat
# ============================================================================
# Removes bloatware applications from the unpacked project. Triggered
# automatically after ``unpack`` (gated by ``settings.auto_debloat == '1'``)
# or manually through the right-click menu and the "Debloat" / "Debloat
# (custom list)" buttons.
#
# The default blacklist lives in ``bin/debloat/debloat.txt`` (one app name
# per line). Wildcards are supported: ``*`` matches any chars, ``?`` matches
# a single char. The handler also sweeps a few XML permission files that
# reference the removed packages.

DEFAULT_DEBLOAT_FILE = os.path.join(cwd_path, 'bin', 'debloat', 'debloat.txt')

DEBLOAT_PARTITIONS = [
    'product/app',
    'product/data-app',
    'product/priv-app',
    'product/overlay',
    'system/system/app',
    'system/system/priv-app',
    'system/system/data-app',
    'system_ext/app',
    'system_ext/priv-app',
    'system_ext/data-app',
    'mi_ext/product/app',
    'mi_ext/product/data-app',
    'mi_ext/product/priv-app',
    'mi_ext/system/app',
    'mi_ext/system/priv-app',
    'mi_ext/system_ext/app',
    'vendor/app',
    'vendor/priv-app',
    'odm/app',
    'odm/priv-app',
]

DEBLOAT_EXTRA_FILES = [
    'product/etc/permissions/cn.google.services.xml',
    'product/etc/permissions/com.google.android.gms.xml',
    'product/etc/permissions/privapp-permissions-google.xml',
    'product/etc/permissions/privapp-permissions-microsoft.xml',
    'product/etc/permissions/privapp-permissions-facebook.xml',
    'product/etc/sysconfig/Google-Config-v2.xml',
    'product/etc/sysconfig/pixel.xml',
    'system_ext/etc/permissions/privapp-permissions-google.xml',
    'mi_ext/etc/permissions/cn.google.services.xml',
]


def _parse_debloat_entries(raw_lines):
    """Parse the raw lines of a debloat list.

    Each line is trimmed of trailing comments / blanks / commas. Wildcards
    (``*`` and ``?``) are translated to their regex equivalents. The result
    is a list of ``(raw_name, compiled_regex)`` tuples that preserves the
    original entry for logging.
    """
    entries = []
    seen = set()
    for raw in raw_lines:
        if not raw:
            continue
        name = raw.split('#', 1)[0].strip().rstrip(',').strip()
        if not name or name in seen:
            continue
        seen.add(name)
        pattern = re.escape(name).replace(r'\*', '.*').replace(r'\?', '.')
        try:
            entries.append((name, re.compile(f'^{pattern}$')))
        except re.error as exc:
            print(f"[debloat] Skipping invalid pattern '{name}': {exc}")
    return entries


def _scan_debloat_entries(partition_dir, entries):
    """Yield ``(rel_path, target_path, kind, matched_name)`` for each entry
    that matches a file or directory directly inside ``partition_dir``.
    """
    if not os.path.isdir(partition_dir) or not entries:
        return
    try:
        children = os.listdir(partition_dir)
    except OSError as exc:
        print(f"[debloat] Cannot list {partition_dir}: {exc}")
        return
    for child in children:
        target = os.path.join(partition_dir, child)
        if os.path.isdir(target):
            kind = 'dir'
        elif os.path.isfile(target):
            kind = 'file'
        else:
            continue
        for raw_name, regex in entries:
            if regex.match(child):
                yield (child, target, kind, raw_name)
                break


def debloat_apps(debloat_file=None, partitions=None, extra_cleanup_files=None, select_file=False):
    """Remove bloatware applications from the current project.

    Parameters
    ----------
    debloat_file : str | None
        Path to the debloat list. Defaults to :data:`DEFAULT_DEBLOAT_FILE`.
        When ``select_file`` is True the user is asked to pick a different
        list.
    partitions : list[str] | None
        Which partition sub-directories to scan. Defaults to
        :data:`DEBLOAT_PARTITIONS`.
    extra_cleanup_files : list[str] | None
        Files that should be removed alongside their referenced apps
        (typically XML permission stubs). Defaults to
        :data:`DEBLOAT_EXTRA_FILES`.
    select_file : bool
        When True, open a file picker so the user can override the
        debloat list with one of their own.
    """
    if not project_manger.exist():
        win.message_pop(lang.warn1, "red")
        return

    if select_file:
        chosen = filedialog.askopenfilename(
            title=getattr(lang, 'debloat_select_list', 'Select debloat list'),
            filetypes=[('Debloat List', '*.txt'), ('All Files', '*.*')],
        )
        if not chosen:
            print(getattr(lang, 'debloat_cancelled', '[debloat] Cancelled by user.'))
            return
        debloat_file = chosen

    debloat_file = debloat_file or DEFAULT_DEBLOAT_FILE
    if not os.path.isfile(debloat_file):
        print(f"[debloat] List not found: {debloat_file}")
        win.message_pop(getattr(lang, 'debloat_file_not_found', 'Debloat list not found'))
        return

    with open(debloat_file, 'r', encoding='utf-8', errors='ignore') as fh:
        raw_lines = fh.readlines()

    entries = _parse_debloat_entries(raw_lines)
    if not entries:
        print(f"[debloat] Empty list: {debloat_file}")
        win.message_pop(getattr(lang, 'debloat_empty_list', 'Debloat list is empty'))
        return

    partitions = partitions or DEBLOAT_PARTITIONS
    extra_cleanup_files = extra_cleanup_files or DEBLOAT_EXTRA_FILES

    work = project_manger.current_work_path()
    if not os.path.isdir(work):
        print(f"[debloat] Project folder missing: {work}")
        return

    # Helper: pretty-print a path relative to the current work dir so the
    # debloat log stays one line per entry even when the project is nested
    # deep (e.g. ``~/Downloads/UR-SOURCE/nezha-ota_full-.../Source/``).
    def _rel(p: str) -> str:
        try:
            r = os.path.relpath(p, work)
            return r if not r.startswith('..') else os.path.basename(p)
        except (ValueError, OSError):
            return os.path.basename(p)

    print(f"[debloat] Starting using list: {os.path.basename(debloat_file)}")
    total = 0
    per_partition = {}
    for partition in partitions:
        partition_dir = os.path.join(work, partition)
        for _, target, kind, matched in _scan_debloat_entries(partition_dir, entries):
            try:
                if kind == 'dir':
                    rmdir(target, quiet=True)
                else:
                    os.remove(target)
                total += 1
                per_partition[partition] = per_partition.get(partition, 0) + 1
                print(f"[debloat] Removed {kind}: {_rel(target)} ({matched})")
            except OSError as exc:
                print(f"[debloat] Failed to remove {_rel(target)}: {exc}")

    for rel in extra_cleanup_files:
        target = os.path.join(work, rel)
        if os.path.isfile(target):
            try:
                os.remove(target)
                total += 1
                per_partition[rel] = per_partition.get(rel, 0) + 1
                print(f"[debloat] Removed file: {_rel(target)}")
            except OSError as exc:
                print(f"[debloat] Failed to remove {_rel(target)}: {exc}")

    summary = ', '.join(f'{k}={v}' for k, v in per_partition.items())
    if total:
        print(f"[debloat] Done! Removed {total} item(s). Per partition: {summary}")
    else:
        print(f"[debloat] Done. No matching apps found.")


def _handle_auto_debloat(work_dir, settings):
    """Framework-style handler for ``settings.auto_debloat``.

    Routed by ``_framework_handlers`` only as a discovery aid — the real
    trigger lives in :func:`unpack` so debloat runs *after* every
    partition has been extracted, not after the framework jars are
    staged.
    """
    try:
        debloat_apps()
    except Exception as exc:
        print(f'[auto_debloat] debloat_apps failed: {exc}')


# ============================================================================
# Auto Multi-Language Overlay
# ============================================================================
# Copies language overlay APK files from ``bin/overlay_language/`` into
# the project's ``product/overlay/`` partition. This lets the user
# localise Xiaomi/MIUI ROMs without touching the base APKs.
#
# Configuration: ``bin/setting.ini`` → ``auto_copy_lang = 1``.

DEFAULT_LANG_OVERLAY_SOURCE = os.path.join(cwd_path, 'bin', 'overlay_language')
DEFAULT_LANG_OVERLAY_DEST = 'product/overlay'


def copy_lang_to_overlay(source=None, dest=None) -> None:
    """Copy every file in ``source`` into ``<project>/<dest>``.

    Parameters
    ----------
    source : str | None
        Folder that holds the language overlay APK files. Defaults to
        :data:`DEFAULT_LANG_OVERLAY_SOURCE` (``bin/overlay_language/``).
    dest : str | None
        Path relative to the project work directory. Defaults to
        :data:`DEFAULT_LANG_OVERLAY_DEST` (``product/overlay/``).
    """
    if not project_manger.exist():
        win.message_pop(lang.warn1, "red")
        return

    source = source or DEFAULT_LANG_OVERLAY_SOURCE
    dest_rel = dest or DEFAULT_LANG_OVERLAY_DEST

    if not os.path.isdir(source):
        print(getattr(lang, 'copy_lang_src_missing',
                      '[copy_lang] Source folder not found: {}').format(source))
        return

    work = project_manger.current_work_path()
    dest_abs = os.path.join(work, dest_rel)
    os.makedirs(dest_abs, exist_ok=True)

    try:
        entries = sorted(os.listdir(source))
    except OSError as exc:
        print(f'[copy_lang] Cannot list {source}: {exc}')
        return

    files = [name for name in entries if os.path.isfile(os.path.join(source, name))]
    if not files:
        print(getattr(lang, 'copy_lang_empty', '[copy_lang] No language files found to copy.'))
        return

    print(getattr(lang, 'copy_lang_starting',
                  '[copy_lang] Copying from {} to {}/{} ...').format(
        os.path.basename(source), os.path.basename(work), dest_rel))
    copied = 0
    failed = 0
    for name in files:
        src = os.path.join(source, name)
        dst = os.path.join(dest_abs, name)
        try:
            shutil.copyfile(src, dst)
            copied += 1
            print(f'[copy_lang] Copied {name}')
        except OSError as exc:
            failed += 1
            print(f'[copy_lang] Failed to copy {name}: {exc}')

    print(getattr(lang, 'copy_lang_done',
                  '[copy_lang] Done. Copied: {}, Failed: {}').format(copied, failed))


def _maybe_auto_copy_lang():
    """Run the auto copy-language pass when the toggle is enabled.

    Mirrors :func:`_maybe_auto_debloat` so every ``unpackrom`` branch
    can opt-in with one call. The actual ordering — debloat →
    copy-lang → ... — is driven by :func:`_maybe_run_auto_pipeline`.
    """
    if getattr(settings, 'auto_copy_lang', '0') != '1':
        return
    try:
        copy_lang_to_overlay()
    except Exception as e:
        print(f'[auto_copy_lang] copy_lang_to_overlay failed: {e}')


# ============================================================================
# Move data-app to priv-app
# ============================================================================
# Moves a configurable list of applications from ``product/data-app`` and
# ``product/app`` into ``product/priv-app``. Used to promote apps out of the
# data-only partition so they ship as privileged system apps (required by
# many MIUI/HyperOS apps to retain full functionality after a debloat pass
# or ROM trim).
#
# Configuration: ``bin/setting.ini`` → ``auto_move_data_app = 1``.
# Source list : ``bin/Move data-app to priv-app/List.txt`` (one app
#               directory name per line; ``#`` comments / blank lines
#               ignored). Wildcards (``*``, ``?``) are supported, same as
#               :func:`_parse_debloat_entries`.
#
# Pipeline order in unpackrom / unpack (auto mode):
#     debloat → move_data_app_to_priv_app → copy_gms → copy_lang → q_fix
# move_priv runs *immediately after* debloat so a debloat'd data-app
# folder is promoted to priv-app before any other pass touches the
# project tree.
#
# Behaviour:
#   * scans ``product/app`` and ``product/data-app`` for matches,
#   * if a match is also present inside ``product/priv-app``, the
#     destination is overwritten (the fresh copy from data-app wins),
#   * the source folder is removed only after a successful move,
#   * missing source folders are reported but never treated as an
#     error — partial project layouts (e.g. only ``data-app`` was
#     extracted) must keep working.

DEFAULT_MOVE_DATA_APP_LIST = os.path.join(cwd_path, 'bin', 'Move data-app to priv-app', 'List.txt')

MOVE_DATA_APP_SOURCES = (
    'product/app',
    'product/data-app',
)

MOVE_DATA_APP_DEST = 'product/priv-app'


def _parse_move_entries(raw_lines):
    """Parse ``List.txt`` entries (mirrors :func:`_parse_debloat_entries`).

    Each non-empty, non-comment line is turned into a compiled regex so
    the same wildcard semantics (``*`` / ``?``) as the debloat list work
    here too. Returns ``[(raw_name, compiled_regex), ...]``.
    """
    entries = []
    seen = set()
    for raw in raw_lines:
        if not raw:
            continue
        name = raw.split('#', 1)[0].strip().rstrip(',').strip()
        if not name or name in seen:
            continue
        seen.add(name)
        pattern = re.escape(name).replace(r'\*', '.*').replace(r'\?', '.')
        try:
            entries.append((name, re.compile(f'^{pattern}$')))
        except re.error as exc:
            print(f"[move_priv] Skipping invalid pattern '{name}': {exc}")
    return entries


def move_data_app_to_priv_app(list_file=None, sources=None, dest=None,
                              select_file=False) -> None:
    """Move apps from ``product/{app,data-app}`` into ``product/priv-app``.

    Parameters
    ----------
    list_file : str | None
        Path to the move list. Defaults to
        :data:`DEFAULT_MOVE_DATA_APP_LIST`
        (``bin/Move data-app to priv-app/List.txt``).
    sources : tuple[str, ...] | None
        Project-relative folders to scan. Defaults to
        :data:`MOVE_DATA_APP_SOURCES`.
    dest : str | None
        Project-relative destination folder. Defaults to
        :data:`MOVE_DATA_APP_DEST`.
    select_file : bool
        When True, open a file picker so the user can override the
        list with one of their own.
    """
    if not project_manger.exist():
        win.message_pop(lang.warn1, "red")
        return

    if select_file:
        chosen = filedialog.askopenfilename(
            title=getattr(lang, 'move_priv_select_list',
                          'Select move-data-app-to-priv-app list'),
            filetypes=[('Move List', '*.txt'), ('All Files', '*.*')],
        )
        if not chosen:
            print(getattr(lang, 'move_priv_cancelled',
                          '[move_priv] Cancelled by user.'))
            return
        list_file = chosen

    list_file = list_file or DEFAULT_MOVE_DATA_APP_LIST
    if not os.path.isfile(list_file):
        print(f"[move_priv] List not found: {list_file}")
        win.message_pop(getattr(lang, 'move_priv_file_not_found',
                               'Move list not found'))
        return

    with open(list_file, 'r', encoding='utf-8', errors='ignore') as fh:
        raw_lines = fh.readlines()

    entries = _parse_move_entries(raw_lines)
    if not entries:
        print(f"[move_priv] Empty list: {list_file}")
        win.message_pop(getattr(lang, 'move_priv_empty_list',
                               'Move list is empty'))
        return

    sources = sources or MOVE_DATA_APP_SOURCES
    dest_rel = dest or MOVE_DATA_APP_DEST

    work = project_manger.current_work_path()
    if not os.path.isdir(work):
        print(f"[move_priv] Project folder missing: {work}")
        return

    dest_abs = os.path.join(work, dest_rel)
    os.makedirs(dest_abs, exist_ok=True)

    moved = 0
    overwritten = 0
    failed = 0
    moved_names = []       # ['MIUIGallery', 'MIUIWeather', ...] for the
                           # summary line so the user can see *which* apps
                           # were promoted without drowning the log in
                           # long per-app "src -> dst" entries.
    overwritten_names = []  # ditto, but for the (rare) overwrite branch
    failures = []           # (child, src_rel, error) — printed only on failure

    for src_rel in sources:
        src_dir = os.path.join(work, src_rel)
        if not os.path.isdir(src_dir):
            continue
        try:
            children = os.listdir(src_dir)
        except OSError:
            continue
        for child in children:
            src_path = os.path.join(src_dir, child)
            if not os.path.isdir(src_path):
                # Only directories (APKs ship as folders) participate;
                # stray files are left untouched.
                continue
            matched_name = None
            for raw_name, regex in entries:
                if regex.match(child):
                    matched_name = raw_name
                    break
            if not matched_name:
                continue
            dst_path = os.path.join(dest_abs, child)
            existed = os.path.exists(dst_path)
            try:
                if existed:
                    # Destination already holds a priv-app copy — the
                    # data-app variant wins so the freshly-moved tree
                    # replaces whatever the previous build put there.
                    rmdir(dst_path, quiet=True)
                    overwritten += 1
                    overwritten_names.append(child)
                # shutil.move handles cross-filesystem copies; since
                # both sides live on the same ROM project tree we just
                # want a directory rename.
                shutil.move(src_path, dst_path)
                moved += 1
                moved_names.append(child)
            except OSError as exc:
                failed += 1
                failures.append((child, src_rel, exc))

    # Single concise summary line — one line per pass instead of one
    # line per app. Names are joined inline so the user still sees
    # *which* apps were promoted (avoids the "no idea what changed"
    # black-box of a pure counter).
    def _fmt(label: str, count: int, names: list) -> str:
        if not count:
            return ''
        if names:
            return f'{label} {count} [{", ".join(names)}]'
        return f'{label} {count}'

    parts = [_fmt('Moved', moved, moved_names)]
    if overwritten:
        parts.append(_fmt('Overwritten', overwritten, overwritten_names))
    if failed:
        parts.append(f'Failed {failed}')
    summary = ', '.join(p for p in parts if p)
    if moved or overwritten:
        print(f'[move_priv] Done. {summary}')
    else:
        print(f'[move_priv] Done. No matching apps found.')

    # Failure details (one line per failed app, kept compact).
    for child, src_rel, exc in failures:
        print(f'[move_priv] Failed {child} ({src_rel}): {exc}')


def _maybe_auto_move_data_app():
    """Run :func:`move_data_app_to_priv_app` when the toggle is enabled.

    Mirrors :func:`_maybe_auto_q_fix` and :func:`_maybe_auto_debloat` so
    every ``unpackrom`` branch can opt-in with one call.
    """
    if getattr(settings, 'auto_move_data_app', '0') != '1':
        return
    try:
        move_data_app_to_priv_app()
    except Exception as e:
        print(f'[auto_move_data_app] move_data_app_to_priv_app failed: {e}')


# ============================================================================
# Auto GMS
# ============================================================================
# Copies Google Mobile Services components (apps, priv-app, overlay,
# permissions, sysconfig) from bin/gms/ into the project's product partition.
# Mirrors the copy_lang_to_overlay pattern.
#
# Configuration: bin/setting.ini -> auto_copy_gms = 1
#
# Source directory layout (bin/gms/):
#   product/app/       -> <project>/product/app
#   product/priv-app/ -> <project>/product/priv-app
#   product/overlay/   -> <project>/product/overlay
#   product/etc/permissions/  -> <project>/product/etc/permissions
#   product/etc/sysconfig/    -> <project>/product/etc/sysconfig
#   system_ext/priv-app/      -> <project>/system_ext/priv-app

DEFAULT_GMS_SOURCE = os.path.join(cwd_path, 'bin', 'gms')

# Maps source sub-path (inside bin/gms/) to destination relative path.
# Mirrors bin/gms/<sub> -> <work>/<sub>.  Sub-paths that don't exist on disk
# are silently skipped (see ``copy_gms_to_product``).
GMS_COPY_MAP = (
    ('system_ext/etc/permissions',   'system_ext/etc/permissions'),
    ('product/etc/permissions',       'product/etc/permissions'),
    ('product/etc/sysconfig',        'product/etc/sysconfig'),
    ('product/etc/precust_theme',     'product/etc/precust_theme'),
    ('product/app',                  'product/app'),
    ('product/priv-app',             'product/priv-app'),
    ('product/overlay',              'product/overlay'),
    ('system_ext/app',               'system_ext/app'),
    ('system_ext/priv-app',          'system_ext/priv-app'),
    ('system_ext/overlay',           'system_ext/overlay'),
)


def copy_gms_to_product() -> None:
    """Copy GMS files from ``bin/gms/`` into the current project."""
    if not project_manger.exist():
        win.message_pop(getattr(lang, 'warn1', 'No project open.'), 'red')
        return

    source_root = DEFAULT_GMS_SOURCE
    if not os.path.isdir(source_root):
        print(getattr(lang, 'copy_gms_root_missing',
                      '[copy_gms] GMS source folder not found: {}').format(source_root))
        return

    work = project_manger.current_work_path()

    # Count how many source sections actually exist AND contain content.
    # Empty directories are skipped silently so the log only shows real work.
    def _has_content(path: str) -> bool:
        try:
            for _, _, files in os.walk(path):
                if files:
                    return True
        except OSError:
            pass
        return False

    active_sections = [
        (src, dst) for src, dst in GMS_COPY_MAP
        if os.path.isdir(os.path.join(source_root, src))
        and _has_content(os.path.join(source_root, src))
    ]
    if not active_sections:
        print(getattr(lang, 'copy_gms_empty',
                      '[copy_gms] No GMS source folders found to copy.'))
        return

    print(getattr(lang, 'copy_gms_starting',
                  '[copy_gms] Copying from {} to {}/{} ...').format(
        os.path.basename(source_root), os.path.basename(work), ''))

    total_copied = 0
    total_failed = 0

    for src_rel, dst_rel in active_sections:
        src_abs = os.path.join(source_root, src_rel)
        dst_abs = os.path.join(work, dst_rel)

        try:
            os.makedirs(dst_abs, exist_ok=True)
        except OSError as exc:
            print(getattr(lang, 'copy_gms_section_done',
                          '[copy_gms] {} -> {}: copied {}, failed {}').format(
                src_rel, dst_rel, 0, 1))
            total_failed += 1
            print(f'[copy_gms] Could not create destination {dst_rel}: {exc}')
            continue

        try:
            shutil.copytree(src_abs, dst_abs, dirs_exist_ok=True)
            count = sum(
                len(files) for _, _, files in os.walk(dst_abs)
            )
            total_copied += count
            print(getattr(lang, 'copy_gms_section_done',
                          '[copy_gms] {} -> {}: copied {}, failed {}').format(
                src_rel, dst_rel, count, 0))
        except Exception as exc:
            print(getattr(lang, 'copy_gms_section_done',
                          '[copy_gms] {} -> {}: copied {}, failed {}').format(
                src_rel, dst_rel, 0, 1))
            total_failed += 1
            print(f'[copy_gms] Failed to copy {src_rel}: {exc}')

    print(getattr(lang, 'copy_gms_done',
                  '[copy_gms] Done. Sections: {}, Copied: {}, Failed: {}').format(
        len(active_sections), total_copied, total_failed))


def _maybe_auto_copy_gms():
    """Run the auto copy-gms pass when the toggle is enabled."""
    if getattr(settings, 'auto_copy_gms', '0') != '1':
        return
    try:
        copy_gms_to_product()
    except Exception as e:
        print(f'[auto_copy_gms] copy_gms_to_product failed: {e}')


# ============================================================================
# Auto Q-Fix
# ============================================================================
# Drops a small boot-time property patcher into the unpacked ROM so the
# device boots with a "stock, locked" fingerprint. That makes banking /
# fintech apps and Play Integrity checks behave as if the bootloader
# was never unlocked. Implementation mirrors the structure doc at
# ``cấu trúc auto build/auto_q_fix_structure.txt``.
#
# Configuration: ``bin/setting.ini`` → ``auto_copy_q_fix = 1``.

DEFAULT_QFIX_SOURCE = os.path.join(cwd_path, 'bin', 'q_fix')

Q_FIX_BUILD_PROP_CANDIDATES = (
    'mi_ext/etc/build.prop',        # Xiaomi/HyperOS mod_device codename
    'build.prop',                   # work_dir/build.prop
    'system/build.prop',            # doc's primary path
    'system/system/build.prop',     # HyperOS-style double-system
    'vendor/build.prop',
    'product/build.prop',
    'odm/build.prop',
    'config/build.prop',
)

# Preferred codename keys. ``ro.product.mod_device`` is the Xiaomi /
# HyperOS canonical codename property (e.g. ``nuwa``, ``fuxi``,
# ``nezha``, ``leo``); we check it first so the codename we substitute
# matches the convention ``init.rc`` expects. The other keys are kept
# as graceful fallbacks for non-Xiaomi ROMs. We intentionally do NOT
# fall back to a hard-coded codename here — substituting the wrong
# bootloader string into ``init.rc`` can hard-brick devices, so the
# caller must raise rather than guess.
Q_FIX_CODENAME_KEYS = (
    'ro.product.mod_device',
    'ro.product.odm.device',
    'ro.product.device',
    'ro.product.system.device',
    'ro.product.vendor.device',
    'ro.product.board',
    'ro.product.name',
)


def _iter_build_prop_roots(work_dir):
    """Yield the directories that could conceivably contain a
    ``build.prop`` for the given project layout.

    The unpacked project layout observed in the wild is:

        <project>/Source/system/system/build.prop   (HyperOS split)
        <project>/Source/vendor/build.prop
        <project>/Source/odm/build.prop
        <project>/Source/product/build.prop

    i.e. ``work_dir`` is the partition root that contains ``Source``
    (so for HyperOS split it is the project root, and for single
    layout it is ``<project>/Source/``). ``build.prop`` lives one or
    two system layers deeper than the work directory.

    We therefore probe:

    * ``work_dir`` itself (handles ``<work>/build.prop`` and
      ``<work>/system/build.prop`` when the caller already walks in),
    * one level deeper (handles the HyperOS-style double-system
      ``<work>/system/system/build.prop``),
    * and (only if ``work_dir`` is *not* a partition root that
      already contains ``Source``) one level shallower.

    The split/empty-trailing-slash issue observed in production —
    ``work_dir`` can be ``<project>/`` *or* ``<project>/`` with a
    trailing slash, and helpers under it live at inconsistent depths
    — is handled by walking siblings/children rather than assuming a
    fixed depth.
    """
    if not work_dir:
        return []
    root = work_dir.rstrip(os.sep)
    if not root:
        return []

    roots = [root]

    # Walk one level deeper so a work_dir like
    # ``<project>/Source/`` also probes
    # ``<project>/Source/system/system/build.prop``.
    child = os.path.join(root, 'system')
    if child != root:
        roots.append(child)

    # Walk one level shallower only if we are confident the parent is
    # part of the project tree. The unpacker convention is that the
    # caller passes the *highest* meaningful directory; walking up
    # from ``<project>/Source/`` lands on ``<project>/`` which
    # usually does **not** contain build.prop. We add the parent only
    # when it is not the filesystem root and not the OS drive root
    # (``C:\`` on Windows).
    parent = os.path.dirname(root)
    drive, _ = os.path.splitdrive(parent)
    if (
        parent
        and parent != root
        and os.path.dirname(parent)  # not the topmost ancestor
        and parent != drive          # not the drive root
    ):
        roots.append(parent)

    seen = set()
    deduped = []
    for r in roots:
        if r and r not in seen:
            seen.add(r)
            deduped.append(r)
    return deduped


def _read_codename_from_build_prop(work_dir):
    """Return the device codename (``ro.product.mod_device`` etc.) from
    the first ``build.prop`` we can find under ``work_dir``.

    Searches :data:`Q_FIX_BUILD_PROP_CANDIDATES` inside every directory
    yielded by :func:`_iter_build_prop_roots`. Within each file we
    look for the keys in :data:`Q_FIX_CODENAME_KEYS` in order — this
    keeps the primary behaviour (use ``ro.product.mod_device`` for
    HyperOS, ``ro.product.odm.device`` for stock AOSP) while
    gracefully cascading through other ``ro.product.*.device``
    variants.

    Returns ``None`` when no build.prop exposes a recognisable
    codename. The caller (``add_q_fix``) is responsible for raising a
    clear error in that case — we never substitute a hard-coded
    fallback because writing the wrong bootloader string into
    ``init.rc`` can hard-brick Xiaomi devices.
    """
    roots = _iter_build_prop_roots(work_dir)
    print(f'[q_fix] _read_codename_from_build_prop work_dir={os.path.basename(work_dir)!r}')
    print(f'[q_fix]   roots={[os.path.basename(r.rstrip(os.sep)) or r for r in roots]}')

    for root in roots:
        for rel in Q_FIX_BUILD_PROP_CANDIDATES:
            path = os.path.join(root, rel)
            if not os.path.isfile(path):
                continue
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                    file_props = {}
                    for line in fh:
                        line = line.strip()
                        if not line or '=' not in line or line.startswith('#'):
                            continue
                        k, v = line.split('=', 1)
                        file_props[k.strip()] = v.strip()
                for key in Q_FIX_CODENAME_KEYS:
                    value = file_props.get(key, '')
                    if value:
                        print(f'[q_fix]   {_q_short(path, work_dir)} -> {key}={value}')
                        return value
            except OSError as exc:
                print(f'[q_fix]   OSError reading {_q_short(path, work_dir)}: {exc}')
    print(
        '[q_fix]   no codename property found in any candidate build.prop; '
        'caller must handle the missing codename explicitly'
    )
    return None


def _read_text(path, fallback=''):
    if not path or not os.path.isfile(path):
        return fallback
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
            return fh.read()
    except OSError:
        return fallback


def _write_text(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', errors='ignore') as fh:
        fh.write(content)


def _q_short(path: str, work_dir: str | None = None) -> str:
    """Pretty-print a path for the ``[q_fix]`` log.

    Returns the path relative to ``work_dir`` when possible, otherwise
    just the basename. This keeps lines like

        [q_fix] Da patch init.rc: system/system/etc/init/hw/init.rc

    instead of repeating the long ``Downloads/UR-SOURCE/.../Source/``
    prefix on every step.
    """
    if not path:
        return ''
    if work_dir:
        try:
            r = os.path.relpath(path, work_dir)
            if not r.startswith('..'):
                return r
        except (ValueError, OSError):
            pass
    return os.path.basename(path)


def _copy_q_fix_binary(src_root, work_dir):
    """Step 1: copy ``<src_root>/q_fix`` → ``<work>/system/system/bin/q_fix``.

    Returns ``True`` on success, ``False`` if the source binary is
    missing (caller decides whether to abort the whole patch).
    """
    src = os.path.join(src_root, 'q_fix')
    dst = os.path.join(work_dir, 'system', 'system', 'bin', 'q_fix')
    if not os.path.isfile(src):
        print(f'[q_fix] Source binary not found: {os.path.basename(src)}')
        return False
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        # Best-effort chmod; some filesystems ignore it but Android
        # init needs at least the executable bit set.
        try:
            os.chmod(dst, 0o755)
        except OSError:
            pass
        print(f'[q_fix] Da copy vao: {_q_short(dst, work_dir)}')
        return True
    except OSError as exc:
        print(f'[q_fix] Failed to copy binary: {exc}')
        return False


def _patch_system_file_contexts(src_root, work_dir):
    """Step 2: append the q_fix SELinux context to the project's
    ``config/system_file_contexts`` (the file the pack step applies to
    the system image).
    """
    src = os.path.join(src_root, 'system_file_contexts.txt')
    dst = os.path.join(work_dir, 'config', 'system_file_contexts')
    content = _read_text(src, '').rstrip() + '\n'
    existing = _read_text(dst, '')
    line = '/system/system/bin/q_fix u:object_r:q_fix_exec:s0'
    if line in existing:
        print(f'[q_fix] system_file_contexts already patched.')
        return
    new_text = (existing.rstrip() + '\n' + content).lstrip('\n')
    _write_text(dst, new_text)
    print(f'[q_fix] Da them SELinux context vao: {_q_short(dst, work_dir)}')


def _patch_init_rc(src_root, work_dir, codename):
    """Step 3: substitute ``{ro.product.odm.device}`` in the q_fix
    template with ``codename`` and append the resulting block to the
    ROM's ``system/system/etc/init/hw/init.rc``.
    """
    src = os.path.join(src_root, 'init.rc')
    dst = os.path.join(work_dir, 'system', 'system', 'etc', 'init', 'hw', 'init.rc')
    template = _read_text(src, '')
    if not template:
        print(f'[q_fix] init.rc template missing: {os.path.basename(src)}')
        return
    block = template.replace('{ro.product.odm.device}', codename)

    existing = _read_text(dst, '')
    # Idempotency: skip when the block is already present, either as the
    # raw template placeholder or as a previous patched injection.
    if ('{ro.product.odm.device}' in existing
            or 'q_fix -n ro.bootloader' in existing):
        print(f'[q_fix] init.rc already patched.')
        return
    new_text = (existing.rstrip() + '\n' + block).lstrip('\n')
    _write_text(dst, new_text)
    print(f'[q_fix] Da patch init.rc: {_q_short(dst, work_dir)}')


def _patch_plat_sepolicy(src_root, work_dir):
    """Step 4: merge the q_fix SELinux policy definitions into the
    project's ``system/system/etc/selinux/plat_sepolicy.cil``.
    """
    src = os.path.join(src_root, 'plat_sepolicy.cil.txt')
    dst = os.path.join(work_dir, 'system', 'system', 'etc', 'selinux',
                       'plat_sepolicy.cil')
    block = _read_text(src, '').strip()
    if not block:
        print(f'[q_fix] plat_sepolicy.cil template missing: {os.path.basename(src)}')
        return
    existing = _read_text(dst, '')
    if '(type q_fix_exec)' in existing:
        print(f'[q_fix] plat_sepolicy.cil already patched.')
        return
    new_text = (existing.rstrip() + '\n\n' + block).lstrip('\n')
    _write_text(dst, new_text)
    print(f'[q_fix] Da patch plat_sepolicy.cil: {_q_short(dst, work_dir)}')


def _patch_plat_file_contexts(src_root, work_dir):
    """Step 5: insert the q_fix file-context line at the correct
    alphabetical position inside ``plat_file_contexts``.
    """
    src = os.path.join(src_root, 'plat_file_contexts.txt')
    dst = os.path.join(work_dir, 'system', 'system', 'etc', 'selinux',
                       'plat_file_contexts')
    line = _read_text(src, '').rstrip()
    if not line:
        print(f'[q_fix] plat_file_contexts template missing: {os.path.basename(src)}')
        return
    existing = _read_text(dst, '').splitlines()
    if any('q_fix' in l for l in existing):
        print(f'[q_fix] plat_file_contexts already patched.')
        return
    # Find the alphabetical insertion point — the q_fix line must sit
    # next to its siblings starting with the same prefix.
    new_lines = list(existing) + [line]
    new_lines.sort()
    insert_idx = new_lines.index(line)
    new_text = '\n'.join(new_lines) + '\n'
    _write_text(dst, new_text)
    print(f'[q_fix] Da chen q_fix file_contexts vao dong {insert_idx + 1}: {_q_short(dst, work_dir)}')


# -------------------------------------------------------------------
#  ROM information file generation
# -------------------------------------------------------------------

# Keys to extract from vendor_dlkm/etc/build.prop for the info file.
_ROM_INFO_FIELDS = (
    ('ro.product.vendor_dlkm.marketname',    'Market Name'),
    ('ro.product.name_for_attestation',      'Codename'),
    ('ro.vendor_dlkm.build.version.incremental', 'Build Version'),
    ('ro.vendor_dlkm.build.version.release', 'Android Version'),
)


def generate_rom_info(work_dir=None, output_name='HyperUR ROM Information.txt'):
    """Write a one-line ROM info text file from the unpacked project.

    Reads ``vendor_dlkm/etc/build.prop`` (or the closest equivalent)
    under ``work_dir`` and writes ``<work>/<output_name>`` containing:

        Market Name     : <marketname>
        Codename        : <name_for_attestation>
        Build Version   : <version.incremental>
        Android Version : <version.release>

    Parameters
    ----------
    work_dir: path to the project root (defaults to
        :func:`project_manger.current_work_path`).
    output_name: filename for the generated text file.
    """
    work = work_dir or project_manger.current_work_path()
    if not work or not os.path.isdir(work):
        print('[rom_info] ABORT: project folder not found')
        return

    prop_path = os.path.join(work, 'Source', 'vendor_dlkm', 'etc', 'build.prop')
    if not os.path.isfile(prop_path):
        # Fallback: scan for any vendor_dlkm/etc/build.prop anywhere under work
        found = None
        for dirpath, _, filenames in os.walk(work):
            if dirpath.endswith('vendor_dlkm' + os.sep + 'etc') or \
               dirpath.endswith('vendor_dlkm\\etc'):
                candidate = os.path.join(dirpath, 'build.prop')
                if os.path.isfile(candidate):
                    found = candidate
                    break
        if found:
            prop_path = found
        else:
            print(f'[rom_info] ABORT: vendor_dlkm/etc/build.prop not found under {work}')
            return

    try:
        props = {}
        with open(prop_path, 'r', encoding='utf-8', errors='ignore') as fh:
            for line in fh:
                line = line.strip()
                if not line or '=' not in line or line.startswith('#'):
                    continue
                k, v = line.split('=', 1)
                props[k.strip()] = v.strip()
    except OSError as exc:
        print(f'[rom_info] OSError reading {prop_path}: {exc}')
        return

    lines = []
    for key, label in _ROM_INFO_FIELDS:
        value = props.get(key, '(not found)')
        lines.append(f'{label:<22}: {value}')

    out_path = os.path.join(work, output_name)
    try:
        with open(out_path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines) + '\n')
        print(f'[rom_info] Written: {out_path}')
    except OSError as exc:
        print(f'[rom_info] OSError writing {out_path}: {exc}')


def add_q_fix(source=None) -> None:
    """Patch the unpacked project with the q_fix boot-property trick.

    Performs the five steps documented in
    ``cấu trúc auto build/auto_q_fix_structure.txt``:

      1. Copy ``q_fix`` binary into ``<work>/system/system/bin/``
      2. Append its SELinux context to ``<work>/config/system_file_contexts``
      3. Inject the post-fs-data block into the system ``init.rc``
      4. Merge the ``q_fix_exec`` SELinux type into ``plat_sepolicy.cil``
      5. Insert the ``/system/bin/q_fix`` context into ``plat_file_contexts``

    ``source`` defaults to :data:`DEFAULT_QFIX_SOURCE`
    (``bin/q_fix/``).
    """
    if not project_manger.exist():
        win.message_pop(lang.warn1, "red")
        return

    source = source or DEFAULT_QFIX_SOURCE
    work = project_manger.current_work_path()
    if not os.path.isdir(work):
        print(f'[q_fix] Project folder missing: {work}')
        return

    if not _copy_q_fix_binary(source, work):
        return
    codename = _read_codename_from_build_prop(work)
    if not codename:
        win.message_pop(
            lang.warn1 if hasattr(lang, 'warn1') else 'Warning',
            "red",
        )
        print(
            '[q_fix] ABORT: could not determine device codename from '
            'any candidate build.prop. Patches were NOT applied.'
        )
        return
    _patch_system_file_contexts(source, work)
    _patch_init_rc(source, work, codename)
    _patch_plat_sepolicy(source, work)
    _patch_plat_file_contexts(source, work)
    print(f'[q_fix] Done. codename={codename}')


def copy_q_fix_to_bin():
    """UI-friendly alias matching the structure doc's "Copy q_fix to bin"
    menu label. Delegates to :func:`add_q_fix`.
    """
    add_q_fix()


def _maybe_auto_q_fix():
    """Run :func:`add_q_fix` when ``settings.auto_copy_q_fix`` is enabled.

    Mirrors :func:`_maybe_auto_debloat` and :func:`_maybe_auto_copy_lang`
    so every ``unpackrom`` branch can opt-in with one call.
    """
    if getattr(settings, 'auto_copy_q_fix', '0') != '1':
        return
    try:
        add_q_fix()
    except Exception as e:
        print(f'[auto_copy_q_fix] add_q_fix failed: {e}')


# ============================================================================
# Add App (apply_app_mod / add_apk)
# ============================================================================
# Promotes a curated list of system apps (Gallery, Weather, SecurityCenter,
# ThemeManager, SoundRecorder, ScreenRecorder, ...) into the project's
# ``product/{priv-app,etc/permissions}`` tree, plus a thermal-level → FPS map
# dropped into ``vendor/etc/display``.
#
# Sources:
#   * ``bin/App/<OS>_<Ax>/``        — version-specific app bundles, e.g.
#     ``OS3_16``, ``OS2_15``. Each folder typically contains:
#       - ``permissions/``              priv-app whitelist + zos-permissions
#       - ``priv-app/<pkg>/<pkg>.apk``  APK + ``lib/`` native libs to merge
#       - ``*.apk`` at the folder root  app-level APKs that must replace
#                                       every same-named ``*.apk`` in the
#                                       unpacked project tree
#   * ``bin/App/thermallevel_to_fps.xml`` — shared thermal map, copied
#     verbatim to ``<work>/vendor/etc/display/thermallevel_to_fps.xml``.
#
# Version selection:
#   * ``ro.mi.os.version.incremental`` → third character after ``OS``
#     (``OS3.0.219.0…`` → ``OS3``).
#   * ``ro.system.build.version.release`` → Android major (15 / 14 …).
#   * Pattern looked up, in order:
#         ``<OS>_<Ax>``  e.g. ``OS3_16``
#         ``<OS>_A<x>``  e.g. ``OS3_A16``
#         ``<OS>``       legacy fallback
#         ``<OS>_*``     wildcard scan if nothing above matched.
#
# Pipeline order (unpackrom auto):
#     debloat → move_priv → copy_gms → copy_lang → q_fix → add_app
# ``add_app`` runs LAST so the app mod never collides with anything the
# earlier passes removed or relocated.
DEFAULT_APP_MOD_BASE = os.path.join(cwd_path, 'bin', 'App')
DEFAULT_APP_MOD_THERMAL_FILE = os.path.join(
    DEFAULT_APP_MOD_BASE, 'thermallevel_to_fps.xml')
APP_MOD_THERMAL_DEST = 'vendor/etc/display/thermallevel_to_fps.xml'

# Partition roots used by ``apply_app_mod``. The first hit wins.
APP_MOD_PARTITION_ROOTS = (
    'product',          # modern ROMs (HyperOS / MIUI 14+)
    'system_ext',       # MIUI 12-13
    'system',           # legacy
)


def _get_build_prop_value(work: str, key: str) -> str | None:
    """Walk every ``build.prop`` under ``work`` and return the first
    non-empty value for ``key=`` (case-sensitive on Android, but we also
    try a case-insensitive fallback so author typos in the source ROM
    don't trip the lookup).

    Returns ``None`` if nothing matches. Skips the common ``.*`` system
    partitions that are actually sparse images (their build.prop values
    come from the same source anyway).
    """
    if not work or not key:
        return None
    key_eq = f'{key}='
    key_eq_lc = f'{key.lower()}='
    candidates = []
    try:
        for dirpath, _dirnames, filenames in os.walk(work):
            for fn in filenames:
                if fn == 'build.prop':
                    candidates.append(os.path.join(dirpath, fn))
    except OSError:
        return None
    # Sort: prefer ``<work>/<partition>/build.prop`` (top-level
    # candidates) before any deep subtree matches. This mirrors how
    # Android itself reads properties at boot — the canonical
    # ``system/build.prop`` is always loaded first.
    candidates.sort(key=lambda p: (p.count(os.sep), p))

    for path in candidates:
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    if line.startswith(key_eq):
                        val = line[len(key_eq):].strip()
                        if val:
                            return val
                    if line.startswith(key_eq_lc):
                        val = line[len(key_eq_lc):].strip()
                        if val:
                            return val
        except OSError:
            # A single unreadable build.prop must not abort the whole
            # walk — try the next candidate.
            continue
    return None


def _get_android_release(work: str) -> str | None:
    """Return the Android release version as a digit-only string
    (e.g. ``"15"``), stripping any leading ``A``/``a``. ``None`` if
    missing.
    """
    raw = _get_build_prop_value(work, 'ro.system.build.version.release')
    if not raw:
        return None
    raw = str(raw).strip()
    if raw[:1] in ('A', 'a'):
        raw = raw[1:]
    return raw or None


def tk_get_android_major(work: str) -> int | None:
    """Wrapper that returns the Android major version as ``int`` (or
    ``None`` if the value is not parseable). Used by callers that need
    to switch behaviour on Android 14 vs 15+.
    """
    rel = _get_android_release(work)
    if not rel:
        return None
    digits = ''
    for ch in rel:
        if ch.isdigit():
            digits += ch
        else:
            break
    if not digits:
        return None
    try:
        return int(digits)
    except ValueError:
        return None


def _remove_path_force(p: str) -> bool:
    """Best-effort delete of ``p`` (file or directory). Returns
    ``True`` on success (or when ``p`` did not exist), ``False`` if
    the delete failed *and* the path still exists afterwards.
    """
    if not p:
        return True
    if not os.path.lexists(p):
        return True
    try:
        if os.path.isdir(p) and not os.path.islink(p):
            rmtree(p)
        else:
            os.remove(p)
    except (OSError, FileNotFoundError):
        pass
    # Fallback to busybox if Python's rmtree / os.remove left the
    # target behind (mirrors ``rmdir``).
    if os.path.lexists(p):
        try:
            call(['busybox', 'rm', '-rf', p], out=False)
        except Exception:
            pass
    return not os.path.lexists(p)


def _resolve_partition_root(work: str, name: str) -> str | None:
    """Return the first existing partition root for ``name``. Looks in
    APP_MOD_PARTITION_ROOTS in order, then falls back to any subdir of
    ``work`` whose prefix matches ``name``. Returns ``None`` if nothing
    matches.
    """
    if not work:
        return None
    for root_name in APP_MOD_PARTITION_ROOTS:
        cand = os.path.join(work, root_name)
        if os.path.isdir(cand):
            return cand
    try:
        for entry in os.listdir(work):
            full = os.path.join(work, entry)
            if not os.path.isdir(full):
                continue
            if entry == name or entry.startswith(name):
                return full
    except OSError:
        pass
    return None


def _merge_item(src: str, dst: str, quiet: bool = False) -> bool:
    """Copy ``src`` (file or directory) to ``dst``, deleting any
    existing target first so we always end up with the freshest copy.
    Returns ``True`` on success.
    """
    if not os.path.lexists(src):
        return False
    if not _remove_path_force(dst):
        if not quiet:
            print(f'[AppMod] Cannot remove existing {dst}')
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        if os.path.isdir(src) and not os.path.islink(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        return True
    except (OSError, shutil.Error) as exc:
        if not quiet:
            print(f'[AppMod] Failed to merge {src} -> {dst}: {exc}')
        return False


def _merge_folder(src: str, dst: str, label: str = '') -> int:
    """Copy every entry in ``src`` into ``dst`` via :func:`_merge_item`.

    Returns the number of entries successfully merged. Missing source
    folder is reported (one log line) and treated as a zero-count pass.
    """
    if not src or not os.path.isdir(src):
        if label:
            print(f'[AppMod] {label}: source not found ({src})')
        return 0
    os.makedirs(dst, exist_ok=True)
    count = 0
    for name in os.listdir(src):
        s = os.path.join(src, name)
        d = os.path.join(dst, name)
        if _merge_item(s, d, quiet=True):
            count += 1
        else:
            print(f'[AppMod] {label}: failed to merge {name}')
    return count


def _replace_apk_in_project(work: str, apk_name: str) -> int:
    """Search every ``*.apk`` under ``work`` for one whose basename
    matches ``apk_name`` and replace it with ``bin/App/<…>/<apk_name>``.

    The source APK path is resolved by walking ``DEFAULT_APP_MOD_BASE``
    (the version folder is irrelevant here — any matching file wins).

    Returns the number of APK files replaced in the project.
    """
    if not apk_name:
        return 0
    src_candidates = []
    try:
        for dirpath, _dirs, files in os.walk(DEFAULT_APP_MOD_BASE):
            for fn in files:
                if fn == apk_name:
                    src_candidates.append(os.path.join(dirpath, fn))
    except OSError:
        pass
    if not src_candidates:
        return 0
    # Prefer the deepest match (most specific OS folder) but fall back
    # to any.
    src_candidates.sort(key=lambda p: p.count(os.sep), reverse=True)
    src = src_candidates[0]

    replaced = 0
    try:
        for dirpath, _dirs, files in os.walk(work):
            for fn in files:
                if fn != apk_name:
                    continue
                dst = os.path.join(dirpath, fn)
                if _merge_item(src, dst, quiet=True):
                    replaced += 1
    except OSError:
        pass
    return replaced


def apply_app_mod(work: str, miui_ver_raw: str | None,
                  android_ver: str | int | None) -> int:
    """Apply the curated app-mod bundle to the unpacked project.

    Parameters
    ----------
    work : str
        Project root (already unpacked).
    miui_ver_raw : str | None
        ``ro.mi.os.version.incremental`` (``OS3.0.219.0.VMBCNXM`` …).
    android_ver : str | int | None
        ``ro.system.build.version.release`` (``"15"`` / ``15`` /
        ``"A15"`` …).

    Returns
    -------
    int
        Total number of items successfully copied / merged. Used by
        the caller to print a one-line summary.
    """
    if not project_manger.exist() if hasattr(project_manger, 'exist') else not work:
        if hasattr(win, 'message_pop'):
            win.message_pop(getattr(lang, 'warn1', 'Warning'), 'red')
        return 0
    if not work or not os.path.isdir(work):
        print(f'[AppMod] Project folder missing: {work}')
        return 0

    # ----- Bước 1: Parse OS key + Android key ------------------------
    os_key = ''
    if miui_ver_raw:
        u = str(miui_ver_raw).upper()
        if u.startswith('OS') and len(u) > 2 and u[2].isdigit():
            os_key = 'OS' + u[2]
        elif u.startswith('OS.') and len(u) > 3 and u[3].isdigit():
            os_key = 'OS' + u[3]

    android_clean = ''
    if android_ver is not None:
        android_clean = str(android_ver).strip()
        if android_clean[:1] in ('A', 'a'):
            android_clean = android_clean[1:]
        # Drop any non-digit suffix (e.g. "15+").
        digits = ''
        for ch in android_clean:
            if ch.isdigit():
                digits += ch
            else:
                break
        android_clean = digits

    # ----- Bước 2: Resolve os_version_dir ----------------------------
    os_version_dir = ''
    candidates = []
    if os_key and android_clean:
        candidates.append(os.path.join(DEFAULT_APP_MOD_BASE,
                                       f'{os_key}_{android_clean}'))
        candidates.append(os.path.join(DEFAULT_APP_MOD_BASE,
                                       f'{os_key}_A{android_clean}'))
    if os_key:
        candidates.append(os.path.join(DEFAULT_APP_MOD_BASE, os_key))
    # Fallback: any folder starting with ``<os_key>_``.
    if os_key and os.path.isdir(DEFAULT_APP_MOD_BASE):
        try:
            for entry in os.listdir(DEFAULT_APP_MOD_BASE):
                full = os.path.join(DEFAULT_APP_MOD_BASE, entry)
                if not os.path.isdir(full):
                    continue
                if entry.startswith(f'{os_key}_') or entry == os_key:
                    candidates.append(full)
        except OSError:
            pass
    for cand in candidates:
        if cand and os.path.isdir(cand):
            os_version_dir = cand
            break

    if not os_version_dir:
        print(f'[AppMod] No version folder matched '
              f'(os={os_key!r}, android={android_clean!r})')

    # ----- Bước 3: version-specific merges ----------------------------
    total = 0

    priv_root = _resolve_partition_root(work, 'product')

    if os_version_dir:
        # 3a — priv-app merge.
        priv_src = os.path.join(os_version_dir, 'priv-app')
        if priv_root and os.path.isdir(priv_src):
            total += _merge_folder(priv_src,
                                   os.path.join(priv_root, 'priv-app'),
                                   'priv-app')

        # 3b — permissions merge.
        perm_src = os.path.join(os_version_dir, 'permissions')
        perm_dst = None
        for part_name in APP_MOD_PARTITION_ROOTS:
            cand = os.path.join(work, part_name, 'etc', 'permissions')
            if os.path.isdir(cand):
                perm_dst = cand
                break
        if perm_dst is None and priv_root:
            perm_dst = os.path.join(priv_root, 'etc', 'permissions')
        if perm_dst:
            os.makedirs(perm_dst, exist_ok=True)
            total += _merge_folder(perm_src, perm_dst, 'permissions')

        # 3c — Remove ``cn.google.services.xml`` if present (GMS bundle
        # we ship must not leave duplicate permissions around).
        for part_name in APP_MOD_PARTITION_ROOTS:
            target = os.path.join(work, part_name, 'etc', 'permissions',
                                  'cn.google.services.xml')
            if os.path.isfile(target) and _remove_path_force(target):
                print(f'[AppMod] removed {target}')

        # 3d — root-level ``*.apk`` → rglob replace across project.
        try:
            for fn in os.listdir(os_version_dir):
                if not fn.lower().endswith('.apk'):
                    continue
                replaced = _replace_apk_in_project(work, fn)
                if replaced:
                    total += replaced
                    print(f'[AppMod] replaced {replaced}x {fn}')
        except OSError:
            pass

    # ----- Bước 4: Thermal map (always runs) -------------------------
    if os.path.isfile(DEFAULT_APP_MOD_THERMAL_FILE):
        thermal_dst_root = _resolve_partition_root(work, 'vendor') or work
        thermal_dst = os.path.join(thermal_dst_root, *APP_MOD_THERMAL_DEST
                                   .split('/'))
        os.makedirs(os.path.dirname(thermal_dst), exist_ok=True)
        try:
            shutil.copy2(DEFAULT_APP_MOD_THERMAL_FILE, thermal_dst)
            total += 1
        except OSError as exc:
            print(f'[AppMod] thermal copy failed: {exc}')

    # ----- Bước 5: Summary -------------------------------------------
    print(f'[AppMod] Hoan tat! {total} item da duoc copy/merge.')
    return total


def add_apk() -> None:
    """UI / auto-build entry point. Resolves the project's OS version
    from its ``build.prop`` and forwards to :func:`apply_app_mod`.

    Mirrors :func:`add_q_fix` — safe to call when no project is open.
    """
    work = project_manger.current_work_path() if project_manger else ''
    if not work:
        return
    miui_ver_raw = _get_build_prop_value(
        work, 'ro.mi.os.version.incremental')
    if not miui_ver_raw:
        miui_ver_raw = _get_build_prop_value(
            work, 'ro.miui.ui.version.name')
    android_ver = _get_build_prop_value(
        work, 'ro.system.build.version.release')
    if not miui_ver_raw or not android_ver:
        print('[AppMod] Cannot determine OS / Android version from '
              'build.prop — skipping.')
        return
    apply_app_mod(work, miui_ver_raw, android_ver)


def _maybe_auto_add_apk():
    """Run :func:`add_apk` when the auto-add-app toggle is enabled.

    Pipeline order: debloat → move_priv → copy_gms → copy_lang →
    q_fix → add_app. Wire-in is a single call after ``_maybe_auto_q_fix``
    in every auto branch.
    """
    if getattr(settings, 'auto_add_apk', '0') != '1':
        return
    try:
        add_apk()
    except Exception as e:
        print(f'[auto_add_apk] add_apk failed: {e}')


# ============================================================================
# Copy bin/media (bootanimation.zip + theme/*) into <project>/product/media
# ============================================================================
# Mirrors :func:`copy_gms_to_product` and :func:`copy_lang_to_overlay`.
#
# Source layout : ``bin/media/``
#     bootanimation.zip
#     theme/...
#
# Destination    : ``<project>/product/media/``
#     bootanimation.zip  (ghi đè nếu đã có)
#     theme/             (gộp nội dung, không xóa thư mục con audio/wallpaper)
#
# Configuration : ``bin/setting.ini`` → ``auto_copy_media = 1``.
# Pipeline      : ``debloat → move_priv → copy_gms → copy_lang →
#                  q_fix → add_app → copy_media``
# Runs AFTER app mods so the freshly-added APK / thermal map never
# collides with the theme assets we are about to drop in.
DEFAULT_MEDIA_SOURCE = os.path.join(cwd_path, 'bin', 'media')
MEDIA_DEST = 'product/media'


def copy_media_to_project(work=None, source=None, dest=None) -> None:
    """Copy ``bin/media`` into ``<project>/product/media``.

    - ``bootanimation.zip`` is overwritten (ghi đè khi đã tồn tại).
    - ``theme/`` content is merged; ``audio/`` và ``wallpaper/`` ở đích
      được giữ nguyên vì nguồn không có.
    """
    if not project_manger.exist() if hasattr(project_manger, 'exist') else not work:
        if hasattr(win, 'message_pop'):
            win.message_pop(getattr(lang, 'warn1', 'Warning'), 'red')
        return
    if work is None:
        work = project_manger.current_work_path()
    if not work or not os.path.isdir(work):
        print(f'[copy_media] Project folder missing: {work}')
        return

    src = source or DEFAULT_MEDIA_SOURCE
    dest_rel = dest or MEDIA_DEST
    if not os.path.isdir(src):
        print(f'[copy_media] Source folder not found: {src}')
        return

    dst = os.path.join(work, dest_rel)
    os.makedirs(dst, exist_ok=True)

    copied = 0
    failed = 0
    # Walk the source so we don't accidentally nest the tree when the
    # destination already has a folder of the same name (e.g. ``theme``).
    for dirpath, _dirs, files in os.walk(src):
        rel = os.path.relpath(dirpath, src)
        target_dir = dst if rel == '.' else os.path.join(dst, rel)
        os.makedirs(target_dir, exist_ok=True)
        for name in files:
            src_file = os.path.join(dirpath, name)
            dst_file = os.path.join(target_dir, name)
            try:
                shutil.copy2(src_file, dst_file)
                copied += 1
                print(f'[copy_media] Copied {os.path.relpath(dst_file, work)}')
            except Exception as exc:
                failed += 1
                print(f'[copy_media] Failed to copy {name}: {exc}')
    print(f'[copy_media] Done. Copied: {copied}, Failed: {failed}')


def _maybe_auto_copy_media():
    """Run :func:`copy_media_to_project` when the auto-copy-media toggle is enabled.

    Pipeline order: debloat → move_priv → copy_gms → copy_lang →
    q_fix → add_app → copy_media. Wire-in is a single call after
    ``_maybe_auto_add_apk`` in every auto branch.
    """
    if getattr(settings, 'auto_copy_media', '0') != '1':
        return
    try:
        copy_media_to_project()
    except Exception as e:
        print(f'[auto_copy_media] copy_media_to_project failed: {e}')


def _resolve_fonts_mod_source() -> str | None:
    """Locate ``bin/fonts`` across known project root candidates."""
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], "bin", "fonts"))
    _here = os.path.abspath(__file__)
    base = os.path.dirname(_here)
    for _ in range(3):
        candidates.append(os.path.join(base, "bin", "fonts"))
        base = os.path.dirname(base)
    return next((p for p in candidates if os.path.isdir(p)), None)


def apply_fonts_mod(work=None, source=None) -> bool:
    """Copy and overwrite files from ``bin/fonts`` into ``system/fonts`` or ``system/system/fonts``, preserving other existing fonts."""
    if work is None:
        if hasattr(project_manger, 'exist') and not project_manger.exist():
            if hasattr(win, 'message_pop'):
                win.message_pop(getattr(lang, 'warn1', 'Warning'), 'red')
            return False
        work = project_manger.current_work_path()

    if not work or not os.path.isdir(work):
        print(f'[fonts_mod] Thư mục project không tồn tại: {work}')
        return False

    src_fonts = source if source is not None else _resolve_fonts_mod_source()
    if not src_fonts or not os.path.isdir(src_fonts):
        print(f'[fonts_mod] Không tìm thấy thư mục nguồn bin/fonts: {src_fonts}')
        return False

    has_files = any(files for _, _, files in os.walk(src_fonts))
    if not has_files:
        print(f'[fonts_mod] Thư mục nguồn {src_fonts} trống - hủy thay thế')
        return False

    candidate_bases = []
    for base in (work, os.path.join(work, 'Source')):
        norm = os.path.normpath(base)
        if os.path.isdir(norm) and norm not in candidate_bases:
            candidate_bases.append(norm)

    target_fonts = None
    for base in candidate_bases:
        sar_fonts = os.path.join(base, 'system', 'system', 'fonts')
        non_sar_fonts = os.path.join(base, 'system', 'fonts')
        if os.path.isdir(sar_fonts):
            target_fonts = sar_fonts
            break
        if os.path.isdir(non_sar_fonts):
            target_fonts = non_sar_fonts
            break

    if target_fonts is None:
        for base in candidate_bases:
            sar_sys = os.path.join(base, 'system', 'system')
            non_sar_sys = os.path.join(base, 'system')
            if os.path.isdir(sar_sys):
                target_fonts = os.path.join(sar_sys, 'fonts')
                break
            if os.path.isdir(non_sar_sys):
                target_fonts = os.path.join(non_sar_sys, 'fonts')
                break

    if target_fonts is None:
        print(f'[fonts_mod] Không tìm thấy thư mục system hoặc system/system trong {work}')
        return False

    try:
        os.makedirs(target_fonts, exist_ok=True)
        copied_count = 0
        overwritten_count = 0
        for root_dir, _, files in os.walk(src_fonts):
            rel_dir = os.path.relpath(root_dir, src_fonts)
            dst_dir = target_fonts if rel_dir == '.' else os.path.join(target_fonts, rel_dir)
            os.makedirs(dst_dir, exist_ok=True)
            for fname in files:
                src_file = os.path.join(root_dir, fname)
                dst_file = os.path.join(dst_dir, fname)
                if os.path.lexists(dst_file):
                    overwritten_count += 1
                    if os.path.islink(dst_file):
                        os.unlink(dst_file)
                shutil.copy2(src_file, dst_file)
                copied_count += 1
        rel_target = os.path.relpath(target_fonts, work)
        print(
            f'[fonts_mod] Đã copy {copied_count} files vào {rel_target} '
            f'(ghi đè {overwritten_count} files, giữ nguyên các font khác)'
        )
        return True
    except Exception as exc:
        print(f'[fonts_mod] Lỗi khi copy fonts ({target_fonts}): {exc}')
        return False


def _maybe_fonts_mod():
    """Run :func:`apply_fonts_mod` when the ``fonts_mod`` toggle is enabled."""
    if getattr(settings, 'fonts_mod', '0') != '1':
        return
    try:
        apply_fonts_mod()
    except Exception as e:
        print(f'[fonts_mod] apply_fonts_mod failed: {e}')


# ============================================================================
# Set 1Hz (device_features XML patch for AOD)
# ============================================================================
def _handle_set_1hz(work_dir, settings):
    """Patch device_features XML to enable 1Hz refresh rate.

    Routed by _framework_handlers. Delegates to set_1hz.
    """
    set_1hz(work_dir, settings)


def set_1hz(work_dir=None, settings=None) -> None:
    """Patch XML files in product/etc/device_features to enable 1Hz refresh rate.

    - Replaces ``<integer name="defaultFps">60</integer>`` with the highest
      value found in the same file's ``fpsList`` (e.g. 120, 144, 165).
    - Adds ``<item>90</item>`` and ``<item>1</item>`` to the existing
      ``<integer-array name="fpsList">`` block when missing. Existing items
      (e.g. 144, 165) are preserved.
    """
    import re as _re
    if work_dir is None:
        work_dir = project_manger.current_work_path()
    if not work_dir:
        return
    target_dir = os.path.join(work_dir, 'product', 'etc', 'device_features')
    if not os.path.isdir(target_dir):
        print(f"[set_1hz] Khong tim thay thu muc: {target_dir}")
        return
    default_fps_pattern = _re.compile(r'(<integer\s+name="defaultFps">)60(</integer>)')
    fps_block_pattern = _re.compile(
        r'(<integer-array\s+name="fpsList">)(.*?)(</integer-array>)',
        _re.DOTALL,
    )
    fps_item_pattern = _re.compile(r'<item>\s*(\d+)\s*</item>')
    fps_required = (90, 1)

    def _add_fps_items(match):
        open_tag, body, close_tag = match.group(1), match.group(2), match.group(3)
        existing = [int(v) for v in fps_item_pattern.findall(body)]
        missing = [v for v in fps_required if v not in existing]
        if not missing:
            return match.group(0)
        item_indent_m = _re.search(r'\n([ \t]*)<item>', body)
        item_indent = item_indent_m.group(1) if item_indent_m else '        '
        close_indent_m = _re.search(r'\n([ \t]*)$', body)
        close_indent = close_indent_m.group(1) if close_indent_m else '    '
        values = existing + missing
        # Keep descending order when the original list already was.
        if existing == sorted(existing, reverse=True):
            values = sorted(values, reverse=True)
        items = ''.join(f'\n{item_indent}<item>{v}</item>' for v in values)
        return f'{open_tag}{items}\n{close_indent}{close_tag}'
    
    modified = 0
    scanned = 0
    for root, _, files in os.walk(target_dir):
        for fname in files:
            if not fname.lower().endswith('.xml'):
                continue
            fpath = os.path.join(root, fname)
            scanned += 1
            
            # Extract device codename from filename (e.g., fuxi.xml -> fuxi)
            device_codename = os.path.splitext(fname)[0]
            
            try:
                with open(fpath, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
            except (Exception, BaseException):
                logging.exception('set_1hz: read')
                continue
            original = content
            content = fps_block_pattern.sub(_add_fps_items, content)
            # defaultFps -> highest value found in this file's fpsList.
            # Files without an fpsList are left untouched.
            list_match = fps_block_pattern.search(content)
            if list_match:
                fps_values = [int(v) for v in fps_item_pattern.findall(list_match.group(2))]
                if fps_values:
                    max_fps = max(fps_values)
                    content = default_fps_pattern.sub(
                        lambda m, v=max_fps: f'{m.group(1)}{v}{m.group(2)}',
                        content,
                    )
            
            # Lines to ensure in this XML file (device_codename varies per file)
            lines_to_ensure = [
                '<bool name="support_video_idle_dim">true</bool>',
                '<bool name="support_game_dim">true</bool>',
                f'<string name="support_virtual_call">{device_codename}</string>',
                '<bool name="support_video_dfps">true</bool>',
                '<bool name="support_aod_fullscreen">true</bool>',
                '<bool name="support_power_save_new">true</bool>',
                '<bool name="bluetooth_call_enable">true</bool>',
                '<integer name="default_eyecare_mode">2</integer>',
                '<bool name="support_smart_eyecare">true</bool>',
                '<bool name="support_wild_boost">true</bool>',
                '<bool name="support_wild_boost_bat_perf">true</bool>',
            ]
            
            # Remove old support_virtual_call line if different device codename
            content = _re.sub(
                r'    <string name="support_virtual_call">.*?</string>\n',
                '',
                content,
            )
            
            # Add missing lines after <features> opening tag
            features_pattern = _re.compile(r'(<features>)')
            lines_missing = [line for line in lines_to_ensure if line not in content]
            
            if lines_missing:
                insert_text = ''.join(f'    {line}\n' for line in lines_missing)
                content = features_pattern.sub(rf'\1\n{insert_text}', content, count=1)
            
            if content != original:
                try:
                    with open(fpath, 'w', encoding='utf-8', errors='replace') as f:
                        f.write(content)
                    modified += 1
                    print(f"[set_1hz] Da sua: {fname}")
                except (Exception, BaseException):
                    logging.exception('set_1hz: write')
    print(f"[set_1hz] Hoan tat! Quet {scanned} file XML, sua {modified} file.")


def _maybe_auto_pack_partition(work_path: str, settings_obj):
    """Pack all unpacked partitions into .img files automatically.

    Called by the handler system after unpacking when auto_pack_partition
    is enabled. Builds all partitions using the configured preset:
      - pack_tool       = 'make_ext4fs'
      - compress_format = 'lz4hc'
      - output_format   = 'raw'
      - ext4_size_auto  = True
    
    Args:
        work_path: Project working directory path
        settings_obj: Settings object containing configuration
    
    Note:
        The auto_pack_partition toggle is already checked by the caller,
        so this function runs unconditionally when invoked.
    """
    if not work_path:
        print('[auto_pack_partition] No work_path provided, skipping')
        return
    
    try:
        auto_pack_partition(
            pack_tool='make_ext4fs',
            compress_format='lz4hc',
            output_format='raw',
            ext4_size_auto=True,
            patch_vbmeta=getattr(settings_obj, 'auto_patch_vbmeta', '0') == '1',
            remove_source=getattr(settings_obj, 'auto_remove_source', '0') == '1',
        )
    except Exception as e:
        print(f'[auto_pack_partition] auto_pack_partition failed: {e}')
        logging.exception('_maybe_auto_pack_partition')


def _maybe_auto_set_1hz():
    """Run :func:`set_1hz` when the auto_set_1hz toggle is enabled.

    Mirrors :func:`_maybe_auto_add_apk` so every unpackrom branch can
    opt-in with one call.
    """
    if getattr(settings, 'set_1hz', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        set_1hz(work, settings)
    except Exception as e:
        print(f'[auto_set_1hz] set_1hz failed: {e}')

def _maybe_auto_real_fps():
    if getattr(settings, 'real_fps', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        real_fps(work)
    except Exception as e:
        print(f'[auto_real_fps] real_fps failed: {e}')


def _maybe_auto_fix_advancedTexture():
    if getattr(settings, 'fix_AdvancedTexture', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        fix_AdvancedTexture(work)
    except Exception as e:
        print(f'[auto_fix_advancedTexture] fix_AdvancedTexture failed: {e}')
def fix_nfc(work_dir):
    """Find and move pangu folder from product to project_root/system.
    
    This function:
    1. Searches for a 'pangu' directory inside <work_dir>/product
    2. Merges all contents of pangu into <work_dir>/system. Existing
       directories are merged (never deleted); only files with the same
       path are overwritten.
    3. Removes the empty pangu directory
    
    Parameters
    ----------
    work_dir : str
        The project work directory (e.g., path to unpacked ROM project).
    """
    print("\n🌀 Fixing NFC (moving pangu folder)...")
    
    # Construct paths
    product_dir = os.path.join(work_dir, "product")
    pangu_dir = os.path.join(product_dir, "pangu")
    system_dest = os.path.join(work_dir, "system")
    
    # Check if product directory exists
    if not os.path.isdir(product_dir):
        print(f"    ❌ Product directory not found: {product_dir}")
        return
    
    # Check if pangu directory exists
    if not os.path.isdir(pangu_dir):
        print(f"    ℹ️  Pangu directory not found: {pangu_dir}")
        return
    
    # Ensure system destination exists
    os.makedirs(system_dest, exist_ok=True)
    
    try:
        # List contents of pangu directory
        pangu_contents = os.listdir(pangu_dir)
        if not pangu_contents:
            print(f"    ℹ️  Pangu directory is empty, removing it...")
            os.rmdir(pangu_dir)
            return
        
        moved_count = 0
        failed_items = []
        
        def _merge_move(src, dst):
            """Move src into dst, merging directories instead of replacing them.
            
            Only files that exist in both trees are overwritten. Everything
            else already in dst is left untouched.
            """
            nonlocal moved_count
            src_is_dir = os.path.isdir(src) and not os.path.islink(src)
            if src_is_dir:
                if os.path.lexists(dst) and (os.path.islink(dst) or not os.path.isdir(dst)):
                    raise OSError(f"type conflict: {dst} is not a directory")
                os.makedirs(dst, exist_ok=True)
                for name in os.listdir(src):
                    _merge_move(os.path.join(src, name), os.path.join(dst, name))
                try:
                    os.rmdir(src)
                except OSError:
                    pass
            else:
                if os.path.isdir(dst) and not os.path.islink(dst):
                    raise OSError(f"type conflict: {dst} is a directory")
                if os.path.lexists(dst):
                    os.remove(dst)
                shutil.move(src, dst)
                moved_count += 1
        
        # Merge each item from pangu into system
        for item in pangu_contents:
            src_path = os.path.join(pangu_dir, item)
            dst_path = os.path.join(system_dest, item)
            try:
                _merge_move(src_path, dst_path)
            except Exception as e:
                failed_items.append((item, str(e)))
        
        # Remove pangu directory only if everything was moved out of it
        try:
            os.rmdir(pangu_dir)
        except Exception as e:
            print(f"    ⚠️  Could not remove pangu directory (not empty?): {e}")
        
        # Print results
        print(f"    ✅ NFC fix complete: moved {moved_count} files from {pangu_dir} to {system_dest}")
        if failed_items:
            print(f"    ⚠️  Failed to move {len(failed_items)} items:")
            for item, error in failed_items:
                print(f"       - {item}: {error}")
    
    except Exception as e:
        print(f"    ❌ Error during NFC fix: {e}")


def _maybe_auto_fix_nfc():
    if getattr(settings, 'fix_nfc', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        fix_nfc(work)
    except Exception as e:
        print(f'[auto_fix_nfc] fix_nfc failed: {e}')


# Property chặn gỡ cài đặt app hệ thống trong Security Theme (HyperOS/MIUI).
# Xóa dòng này khỏi mi_ext/etc/build.prop để app hệ thống có thể bị uninstall.
SECURITY_THEME_UNINSTALL_PROP = "ro.miui.support.system.app.uninstall.v2"


def fix_security_theme(work_dir):
    """Xóa dòng ``ro.miui.support.system.app.uninstall.v2=true`` khỏi mi_ext build.prop.

    Property ``ro.miui.support.system.app.uninstall.v2`` khiến Security Theme
    chặn việc gỡ cài đặt app hệ thống. Xóa nó khỏi
    ``<work_dir>/mi_ext/etc/build.prop`` để người dùng gỡ được app hệ thống.

    Args:
        work_dir: Thư mục chứa partition ``mi_ext``.

    Returns:
        True nếu đã xóa ít nhất một dòng, False nếu không có gì để xóa hoặc lỗi.
    """
    print("\n🌀 Fixing Security Theme (uninstall system apps) in mi_ext/etc/build.prop...")

    build_prop_path = os.path.join(work_dir, "mi_ext", "etc", "build.prop")
    if not os.path.isfile(build_prop_path):
        print(f"    ❌ Cannot find {build_prop_path}. Please extract mi_ext partition first.")
        return False

    try:
        with open(build_prop_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except Exception as exc:
        print(f"    ❌ Error reading {build_prop_path}: {exc}")
        return False

    # Khớp cả "key=value" và "key = value", giữ nguyên phần còn lại của dòng.
    pattern = re.compile(
        rf"^[ \t]*{re.escape(SECURITY_THEME_UNINSTALL_PROP)}[ \t]*=.*(?:\r?\n|\Z)",
        re.MULTILINE,
    )
    new_content, count = pattern.subn("", content)

    if not count:
        print(f"    ℹ️ Property '{SECURITY_THEME_UNINSTALL_PROP}' not found - nothing to do.")
        return False

    try:
        with open(build_prop_path, "w", encoding="utf-8", errors="ignore", newline="\n") as f:
            f.write(new_content)
        print(
            f"    ✅ Removed {count} line(s) of '{SECURITY_THEME_UNINSTALL_PROP}' "
            f"from {build_prop_path}"
        )
        return True
    except Exception as exc:
        print(f"    ❌ Error writing {build_prop_path}: {exc}")
        return False


def _maybe_auto_fix_security_theme():
    if getattr(settings, 'fix_security_theme', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        fix_security_theme(work)
    except Exception as e:
        print(f'[auto_fix_security_theme] fix_security_theme failed: {e}')

def _maybe_auto_Unlock_MEMC_frc():
    if getattr(settings, 'Unlock_MEMC_frc', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        Unlock_MEMC_frc(work)
    except Exception as e:
        print(f'[auto_Unlock_MEMC_frc] Unlock_MEMC_frc failed: {e}')


def _maybe_auto_prop():
    if getattr(settings, 'auto_prop', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        project_root = cwd_path
        prop_source = os.path.join(project_root, "bin", "prop", "build.prop")
        build_prop_path = os.path.join(work, "system", "system", "build.prop")
        if not os.path.isfile(prop_source):
            print(f"[auto_prop] source not found: {prop_source}")
            return
        if not os.path.isfile(build_prop_path):
            print(f"[auto_prop] build.prop not found: {build_prop_path}")
            return
        with open(prop_source, "r", encoding="utf-8", errors="ignore") as f:
            extra = f.read()
        with open(build_prop_path, "a", encoding="utf-8", errors="ignore") as f:
            if extra and not extra.endswith("\n"):
                f.write("\n")
            f.write(extra)
        print(f"[auto_prop] appended {len(extra)} chars to {build_prop_path}")
    except Exception as e:
        print(f"[auto_prop] failed: {e}")


def fix_AdvancedTexture(work_dir):
    """Ensure persist.sys.background_blur_supported=true in product/etc/build.prop.
    
    Access product/etc/build.prop, find the line containing
    "persist.sys.background_blur_supported". If not found (or no value),
    append to end of file:
        persist.sys.background_blur_supported=true
        persist.sys.background_blur_version=2
    """
    print("\n🌀 Fixing AdvancedTexture (persist.sys.background_blur_*) in product/etc/build.prop...")
    
    build_prop_path = os.path.join(work_dir, "product", "etc", "build.prop")
    if not os.path.isfile(build_prop_path):
        print(f"    ❌ Cannot find {build_prop_path}. Please extract product partition first.")
        return
    
    target_key = "persist.sys.background_blur_supported"
    target_pattern = re.compile(rf"(^|\n)\s*{re.escape(target_key)}\s*=\s*[^\n]*")
    
    try:
        with open(build_prop_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        with open(build_prop_path, 'r', encoding='latin-1') as f:
            content = f.read()
    except Exception as exc:
        print(f"    ❌ Error reading {build_prop_path}: {exc}")
        return
    
    debug_lines = [
        "debug.game.video.speed=true",
        "debug.game.video.support=true",
    ]
    
    if target_pattern.search(content):
        try:
            new_content = target_pattern.sub(
                lambda m: f"{m.group(1)}{target_key}=true",
                content,
                count=1,
            )
            with open(build_prop_path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(new_content)
            print(f"    ✅ Changed '{target_key}' to '{target_key}=true' in {build_prop_path}")
        except Exception as exc:
            print(f"    ❌ Error modifying {build_prop_path}: {exc}")
            return
        with open(build_prop_path, 'r', encoding='utf-8') as f:
            content = f.read()
    else:
        blur_lines = [
            "persist.sys.background_blur_supported=true",
            "persist.sys.background_blur_version=2",
        ]
        prefix = "" if content.endswith("\n") or not content else "\n"
        try:
            with open(build_prop_path, 'a', encoding='utf-8', newline='\n') as f:
                f.write(prefix + "\n".join(blur_lines) + "\n")
            print(f"    ✅ Added to end of {build_prop_path}: {blur_lines}")
        except Exception as exc:
            print(f"    ❌ Error writing {build_prop_path}: {exc}")
            return
        with open(build_prop_path, 'r', encoding='utf-8') as f:
            content = f.read()
    
    prefix = "" if content.endswith("\n") or not content else "\n"
    try:
        with open(build_prop_path, 'a', encoding='utf-8', newline='\n') as f:
            f.write(prefix + "\n".join(debug_lines) + "\n")
        print(f"    ✅ Added to end of {build_prop_path}: {debug_lines}")
    except Exception as exc:
        print(f"    ❌ Error writing {build_prop_path}: {exc}")


def Unlock_MEMC_frc(work_dir):
    """Ensure ro.vendor.media.video.frc.support=true exists in vendor/build.prop.
    
    If the line already exists, keep it; if file is missing, log warning
    and skip (don't fail the whole function).
    """
    frc_key = "ro.vendor.media.video.frc.support"
    frc_pattern = re.compile(rf"(^|\n)\s*{re.escape(frc_key)}\s*=\s*[^\n]*")
    
    vendor_build_prop = os.path.join(work_dir, "vendor", "build.prop")
    if not os.path.isfile(vendor_build_prop):
        print(f"    ⚠️ Cannot find {vendor_build_prop} - skip {frc_key}.")
        return
    
    print(f"\n🌀 Checking {frc_key} in {vendor_build_prop} ...")
    
    try:
        with open(vendor_build_prop, 'r', encoding='utf-8') as f:
            v_content = f.read()
    except UnicodeDecodeError:
        with open(vendor_build_prop, 'r', encoding='latin-1') as f:
            v_content = f.read()
    except Exception as exc:
        print(f"    ❌ Error reading {vendor_build_prop}: {exc}")
        return
    
    if frc_pattern.search(v_content):
        print(f"    ℹ️ Line containing '{frc_key}' already exists, keeping it.")
        return
    
    try:
        v_prefix = "" if v_content.endswith("\n") or not v_content else "\n"
        with open(vendor_build_prop, 'a', encoding='utf-8', newline='\n') as f:
            f.write(v_prefix + f"{frc_key}=true" + "\n")
        print(f"    ✅ Added to end of {vendor_build_prop}: {frc_key}=true")
    except Exception as exc:
        print(f"    ❌ Error writing {vendor_build_prop}: {exc}")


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
        r"\.method[^\n]*\bonMiuiLongPress\(J\)V\b",
        _re.MULTILINE,
    )
    method_match = method_pattern.search(content)
    if method_match is None:
        print(
            f"\n[ERROR] onMiuiLongPress(J)V not found in "
            f"{os.path.basename(file_path)}"
        )
        return

    end_method_pattern = _re.compile(r"^\s*\.end\s+method\b", _re.MULTILINE)
    end_method_match = end_method_pattern.search(content, method_match.end())
    if end_method_match is None:
        print(f"\n[ERROR] .end method not found for onMiuiLongPress(J)V")
        return

    # The function is intentionally NOT idempotent: re-running it overwrites
    # the method with the canonical body below. The previous
    # "skip-if-marker-present" guard had to be removed because the broken
    # mid-state file already contains ``:try_start_f`` and ``hyperur_cts``
    # markers (just duplicated), so a marker-based skip would leave the
    # broken file untouched. The whole-method rewrite restores the file to
    # the canonical shape on every run.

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

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(
            f"\n[OK] Rewrote onMiuiLongPress(J)V in "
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

    project_root = cwd_path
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
    system_ext_dest = os.path.join(work_dir, "system_ext")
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
        new_getkeyentry = "    invoke-virtual {v1, v0}, Landroid/security/KeyStore2;->getKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;\n\n    move-result-object v1\n\n    invoke-static {p1, v1}, Lcom/ur/manager/UrFrameworkBridge;->maybePatchKeyEntryResponse(Ljava/lang/String;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;\n\n"
        if old_getkeyentry in content:
            content = content.replace(old_getkeyentry, new_getkeyentry)
            patched = True

        old_loadkey = "    invoke-static {v0, p1, v1}, Landroid/security/keystore2/AndroidKeyStoreProvider;->loadAndroidKeyStoreKeyFromKeystore(Landroid/security/KeyStore2;Ljava/lang/String;I)Landroid/security/keystore2/AndroidKeyStoreKey;\n\n    move-result-object v0"
        new_loadkey = "    invoke-static {v0, p1, v1}, Landroid/security/keystore2/AndroidKeyStoreProvider;->loadAndroidKeyStoreKeyFromKeystore(Landroid/security/KeyStore2;Ljava/lang/String;I)Landroid/security/keystore2/AndroidKeyStoreKey;\n\n    move-result-object v0\n\n    invoke-static {p1, v0}, Lcom/ur/manager/UrFrameworkBridge;->maybeSwapLoadedKey(Ljava/lang/String;Ljava/security/Key;)Ljava/security/Key;\n\n"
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

    project_root = cwd_path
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
    system_ext_dest = os.path.join(work_dir, "system_ext")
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
                if not patched_gen and cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskWrite()V":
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
                if not patched_delete and cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskWrite()V":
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
                if not patched_pre_get and cur == "invoke-static {}, Landroid/os/StrictMode;->noteDiskRead()V":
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
            while i < len(lines) and not lines[i].strip().startswith(".end method"):
                cur = lines[i].strip()
                m_ret = _re.match(r"^return-wide v(\d+)$", cur)
                if m_ret:
                    v_lo = int(m_ret.group(1))
                    v_hi = v_lo + 1
                    v_uid = 0 if v_lo >= 1 else v_lo + 2
                    indent = _re.match(r"^(\s*)", lines[i]).group(1)
                    new_lines.append(f"{indent}invoke-static {{}}, Landroid/os/Binder;->getCallingUid()I\n\n")
                    new_lines.append(f"{indent}move-result v{v_uid}\n\n")
                    new_lines.append(f"{indent}invoke-static {{v{v_uid}, v{v_lo}, v{v_hi}}}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeSpoofAccessibilityState(IJ)J\n\n")
                    new_lines.append(f"{indent}move-result-wide v{v_lo}\n\n")
                    new_lines.append(lines[i])
                    add_count += 1
                    i += 1
                    continue
                new_lines.append(lines[i])
                i += 1
            if add_count > 0:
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


def repack_all_classes(work_dir: str) -> None:
    """Re-assemble each ``smali_classes*`` tree under ``work_dir`` back
    into a DEX file.

    For every ``*_unpacked/smali_classes*`` folder found under
    ``work_dir/Source`` (or ``work_dir`` itself when it already points at
    ``Source/``), invoke ``java -jar smali.jar a <dir> -o <dir>.dex``
    with API level 33. On success the directory is removed so the
    framework dir ends up with just the regenerated ``.dex`` plus any
    non-smali entries that were carried along.
    """

    print(f"\n[repack_all_classes]")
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

    smali_jar = os.path.join(source_dir, 'smali.jar')
    if not os.path.isfile(smali_jar):
        print(f'\n[ERROR] smali.jar not found at {smali_jar}; '
              'skipping.')
        return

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
        return

    for dir_path in unpacked_dirs:
        # ``smali_classes*`` -> ``classes*.dex`` (matches baksmali's
        # default naming and the original UsagiBuildRom logic).
        output_name = os.path.basename(dir_path).replace('smali_', '', 1) + '.dex'
        output_path = os.path.join(os.path.dirname(dir_path), output_name)
        print(f'\n[OK] Repacking -> {output_name}')
        try:
            result = subprocess.run(
                [
                    'java', '-jar', smali_jar, 'a',
                    dir_path, '-o', output_path,
                    '--api', '33',
                ],
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                print(f'[DONE]')
                if remove_path_force(pathlib.Path(dir_path)):
                    print(f"\n[OK]     Removed -> {dir_path}")
                else:
                    print(f"\n[ERROR]     Failed: Can't remove {dir_path}")
            else:
                err = (result.stderr or '').strip()
                print(f"\n[ERROR]     Failed: {err}")
        except Exception as exc:
            print(f"\n[ERROR]     Exception: {exc}")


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
        print(f'\n[OK] Repacking -> {jar_name}')
        try:
            result = subprocess.run(
                ['jar', 'cfM', jar_path, '-C', dir_path, '.'],
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                print(f"[DONE]")
                if remove_path_force(pathlib.Path(dir_path)):
                    print(f"\n[OK]     Removed -> {dir_path}")
                else:
                    print(f"\n[ERROR]     Failed: Can't remove {dir_path}")
            else:
                err = (result.stderr or '').strip()
                print(f'\n[ERROR]     Failed: {err}')
        except Exception as exc:
            print(f'\n[ERROR]     Exception: {exc}')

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
        found = _tk_find_first_by_name(target, jar)
        if found:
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
            shutil.copyfile(found, os.path.join(target, jar))
        except (OSError, PermissionError) as exc:
            print(f'[auto_pack_framework] Copy {found} -> {target} failed: {exc}')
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

        for dex_path in dex_files:
            dex_stem = os.path.splitext(os.path.basename(dex_path))[0]
            smali_out = os.path.join(out_dir, f'smali_{dex_stem}')
            try:
                if os.path.exists(smali_out):
                    shutil.rmtree(smali_out, ignore_errors=True)
                os.makedirs(smali_out, exist_ok=True)
                subprocess.run(
                    ['java', '-jar', baksmali_jar, 'd', dex_path, '-o', smali_out],
                    capture_output=True, text=True, check=True,
                )
                print(f'[auto_pack_framework]     Decompiled {os.path.basename(dex_path)} '
                      f'-> smali_{dex_stem}')
            except subprocess.CalledProcessError as exc:
                err = (exc.stderr or '').strip()
                if err:
                    print(f'[auto_pack_framework]     baksmali error on '
                          f'{os.path.basename(dex_path)}: {err}')
                else:
                    print(f'[auto_pack_framework]     baksmali error on '
                          f'{os.path.basename(dex_path)} (exit {exc.returncode})')
            except FileNotFoundError:
                print('[auto_pack_framework]     java not found on PATH - '
                      'skipping DEX decompilation')
                break
            except Exception as exc:
                print(f'[auto_pack_framework]     Failed to decompile '
                      f'{os.path.basename(dex_path)}: {exc}')

    return unpacked_count


def read_sdk(project_dir: str) -> int:
    """Đọc toàn bộ build.prop trong project_dir để tìm ro.system.build.version.sdk
    
    Args:
        project_dir: Thư mục project chứa các partition đã giải nén
        
    Returns:
        Giá trị SDK integer (ví dụ: 34, 35), mặc định 35 nếu không tìm thấy
    """
    import glob
    
    # Tìm tất cả file build.prop trong project
    build_prop_pattern = os.path.join(project_dir, "**", "build.prop")
    build_prop_files = glob.glob(build_prop_pattern, recursive=True)
    
    if not build_prop_files:
        print("\n[WARN] Không tìm thấy file build.prop nào, sử dụng SDK mặc định: 35")
        return 35
    
    # Đọc từng file build.prop để tìm ro.system.build.version.sdk
    for build_prop_path in build_prop_files:
        try:
            with open(build_prop_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('ro.system.build.version.sdk='):
                        sdk_value = line.split('=', 1)[1].strip()
                        try:
                            sdk_int = int(sdk_value)
                            print(f"\n[OK] Đã tìm thấy SDK version: {sdk_int} từ {build_prop_path}")
                            return sdk_int
                        except ValueError:
                            print(f"\n[WARN] Giá trị SDK không hợp lệ: {sdk_value}")
                            continue
        except Exception as exc:
            print(f"\n[WARN] Lỗi khi đọc {build_prop_path}: {exc}")
            continue
    
    print("\n[WARN] Không tìm thấy ro.system.build.version.sdk, sử dụng SDK mặc định: 35")
    return 35


def export_and_decompile_miui_systemui(project_dir: str, work_dir: str = None) -> None:
    """Export MiuiSystemUI.apk from system_ext partition and decompile it.
    
    Args:
        project_dir: Project root directory
        work_dir: Working directory (defaults to project_dir if None)
    """
    import glob
    import subprocess
    
    # Constants
    MIUI_SYSTEM_UI_APK_NAME = "MiuiSystemUI.apk"
    MIUI_SYSTEM_UI_SRC_DIR_NAME = "MiuiSystemUI_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    REDIVISION_JAR_NAME = "redivision.jar"
    REDIVISION_APK_NAME = "MiuiSystemUI_redivision.apk"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir)
    
    dest_dir = work_dir or project_dir
    
    # Resolve system_ext partition root
    system_ext_direct = os.path.join(project_dir, "system_ext")
    system_ext_nested = os.path.join(system_ext_direct, "system_ext")
    
    if os.path.isdir(system_ext_nested):
        system_ext_root = system_ext_nested
    elif os.path.isdir(system_ext_direct):
        system_ext_root = system_ext_direct
    else:
        print("\n[ERROR] Không tìm thấy partition system_ext để xử lý MiuiSystemUI.apk")
        return
    
    # Find MiuiSystemUI.apk
    apk_pattern = os.path.join(system_ext_root, "**", MIUI_SYSTEM_UI_APK_NAME)
    apk_candidates = sorted(glob.glob(apk_pattern, recursive=True))
    
    if not apk_candidates:
        print("\n[ERROR] Không tìm thấy MiuiSystemUI.apk trong system_ext sau khi unpack")
        return
    
    src_apk = apk_candidates[0]
    dest_apk = os.path.join(dest_dir, MIUI_SYSTEM_UI_APK_NAME)
    dest_apk_src = os.path.join(dest_dir, MIUI_SYSTEM_UI_SRC_DIR_NAME)
    apk_editor_src = os.path.join(cwd_path, 'bin', 'apktool', APK_EDITOR_JAR_NAME)
    apk_editor_dst = os.path.join(dest_dir, APK_EDITOR_JAR_NAME)
    redivision_src = os.path.join(cwd_path, 'bin', 'redivision', REDIVISION_JAR_NAME)
    redivision_dst = os.path.join(dest_dir, REDIVISION_JAR_NAME)
    redivision_apk = os.path.join(dest_dir, REDIVISION_APK_NAME)
    
    print(f"\n[OK] Tìm thấy {MIUI_SYSTEM_UI_APK_NAME}: {src_apk}")
    
    # Copy APK to work directory
    try:
        if os.path.exists(dest_apk):
            os.remove(dest_apk)
        shutil.copy2(src_apk, dest_apk)
        print(f"\n[OK] Đã xuất {MIUI_SYSTEM_UI_APK_NAME} -> {dest_apk}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi xuất {MIUI_SYSTEM_UI_APK_NAME}: {exc}")
        return
    
    # Copy APKEditor.jar
    if not os.path.isfile(apk_editor_src):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_src}")
        return
    
    try:
        if os.path.exists(apk_editor_dst):
            os.remove(apk_editor_dst)
        shutil.copy2(apk_editor_src, apk_editor_dst)
        print(f"\n[OK] Đã copy {APK_EDITOR_JAR_NAME} -> {apk_editor_dst}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi copy {APK_EDITOR_JAR_NAME}: {exc}")
        return
    
    # Copy redivision.jar
    redivision_ready = False
    if not os.path.isfile(redivision_src):
        print(f"\n[WARN] Không tìm thấy {REDIVISION_JAR_NAME} tại {redivision_src}")
    else:
        try:
            if os.path.exists(redivision_dst):
                os.remove(redivision_dst)
            shutil.copy2(redivision_src, redivision_dst)
            redivision_ready = True
            print(f"\n[OK] Đã copy {REDIVISION_JAR_NAME} -> {redivision_dst}")
        except Exception as exc:
            print(f"\n[WARN] Lỗi khi copy {REDIVISION_JAR_NAME}: {exc}")

    # Detect OS3 + Android 15 (run DEX redivision before decompile)
    miui_ver_raw = _get_build_prop_value(project_dir, 'ro.mi.os.version.incremental')
    if not miui_ver_raw:
        miui_ver_raw = _get_build_prop_value(project_dir, 'ro.miui.ui.version.name')
    os_key = ''
    if miui_ver_raw:
        u = str(miui_ver_raw).strip().upper()
        if u.startswith('OS') and len(u) > 2 and u[2].isdigit():
            os_key = 'OS' + u[2]
        elif u.startswith('OS.') and len(u) > 3 and u[3].isdigit():
            os_key = 'OS' + u[3]

    android_major = tk_get_android_major(project_dir)
    is_a15 = (android_major == 15) if android_major is not None else (APK_EDITOR_FRAMEWORK_VERSION == 35)
    is_os3_a15 = (os_key == 'OS3') and is_a15

    if is_os3_a15:
        if not redivision_ready or not os.path.isfile(redivision_dst):
            print(f"\n[ERROR] ROM là OS3 A15 nhưng không tìm thấy {REDIVISION_JAR_NAME} tại {redivision_src}")
            return
        try:
            if os.path.exists(redivision_apk):
                os.remove(redivision_apk)
            cmd_rediv = [
                "java",
                "-jar",
                REDIVISION_JAR_NAME,
                MIUI_SYSTEM_UI_APK_NAME,
            ]
            print(f"\n[OK] Phát hiện ROM OS3 A15, đang chạy {REDIVISION_JAR_NAME} {MIUI_SYSTEM_UI_APK_NAME} ...")
            rediv_result = subprocess.run(cmd_rediv, capture_output=True, text=True, cwd=dest_dir)
            if rediv_result.stdout and rediv_result.stdout.strip():
                print(rediv_result.stdout.strip())
            if rediv_result.returncode != 0 or not os.path.isfile(redivision_apk):
                err = (rediv_result.stderr or rediv_result.stdout or "").strip()
                if err:
                    print(f"\n[ERROR] Lỗi khi chạy {REDIVISION_JAR_NAME}: {err}")
                else:
                    print(f"\n[ERROR] Lỗi khi chạy {REDIVISION_JAR_NAME} (exit code {rediv_result.returncode})")
                return
            os.remove(dest_apk)
            os.replace(redivision_apk, dest_apk)
            print(f"\n[OK] Đã thay thế {MIUI_SYSTEM_UI_APK_NAME} bằng {REDIVISION_APK_NAME}")
        except FileNotFoundError:
            print(f"\n[ERROR] Không tìm thấy Java để chạy {REDIVISION_JAR_NAME}")
            return
        except Exception as exc:
            print(f"\n[ERROR] Lỗi khi chạy {REDIVISION_JAR_NAME}: {exc}")
            return

    # Decompile APK
    try:
        if os.path.exists(dest_apk_src):
            shutil.rmtree(dest_apk_src)
        
        cmd = [
            "java",
            "-jar",
            apk_editor_dst,
            "d",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            dest_apk,
            "-o",
            dest_apk_src,
        ]
        print(f"\n[OK] Đang decompile {MIUI_SYSTEM_UI_APK_NAME} -> {dest_apk_src} ...")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=dest_dir)
        
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            if err:
                print(f"\n[ERROR] Lỗi khi decompile {MIUI_SYSTEM_UI_APK_NAME}: {err}")
            else:
                print(f"\n[ERROR] Lỗi khi decompile {MIUI_SYSTEM_UI_APK_NAME} (exit code {result.returncode})")
            return
        
        if os.path.isdir(dest_apk_src):
            print(f"\n[OK] Đã decompile xong {MIUI_SYSTEM_UI_APK_NAME}")
        else:
            print(f"\n[WARN] Lệnh decompile đã chạy nhưng không tạo thư mục {dest_apk_src}")
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi decompile {MIUI_SYSTEM_UI_APK_NAME}: {exc}")

def fix_recompile(output_dir: str) -> None:
    """Fix @style/null -> @null in MiuiSystemUI styles.xml files.
    
    Args:
        output_dir: Directory containing the decompiled MiuiSystemUI source
    """
    MIUI_SYSTEM_UI_SRC_DIR_NAME = "MiuiSystemUI_apk_src"
    apk_src_dir = os.path.join(output_dir, MIUI_SYSTEM_UI_SRC_DIR_NAME)
    
    if not os.path.isdir(apk_src_dir):
        print(f"    Bỏ qua fix recompile, không tìm thấy: {apk_src_dir}")
        return
    
    targets = [
        os.path.join(apk_src_dir, "resources", "package_1", "res", "values", "styles.xml"),
        os.path.join(apk_src_dir, "resources", "package_1", "res", "values-night", "styles.xml"),
    ]
    
    for path in targets:
        if not os.path.isfile(path):
            print(f"    Bỏ qua fix recompile, không tìm thấy: {path}")
            continue
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            count = content.count("@style/null")
            if count == 0:
                continue
            
            with open(path, 'w', encoding='utf-8', errors='ignore') as f:
                f.write(content.replace("@style/null", "@null"))
            
            print(f"    Đã thay {count} '@style/null' -> '@null' trong {os.path.basename(path)}")
        except Exception as exc:
            print(f"    Lỗi khi sửa {path}: {exc}")


def recompile_miui_systemui(output_dir: str, project_dir: str = None) -> bool:
    """Recompile MiuiSystemUI.apk from decompiled source.
    
    Args:
        output_dir: Directory containing the decompiled source
        project_dir: Project directory to read SDK version (defaults to output_dir)
        
    Returns:
        True if successful, False otherwise
    """
    import subprocess
    
    # Constants
    MIUI_SYSTEM_UI_APK_NAME = "MiuiSystemUI.apk"
    MIUI_SYSTEM_UI_SRC_DIR_NAME = "MiuiSystemUI_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir or output_dir)
    
    apk_src_dir = os.path.join(output_dir, MIUI_SYSTEM_UI_SRC_DIR_NAME)
    output_apk = os.path.join(output_dir, MIUI_SYSTEM_UI_APK_NAME)
    apk_editor_in_workdir = os.path.join(output_dir, APK_EDITOR_JAR_NAME)
    
    # Try to find APKEditor.jar in work directory first, then in bin/apktool
    if os.path.isfile(apk_editor_in_workdir):
        apk_editor_jar = apk_editor_in_workdir
    else:
        apk_editor_jar = os.path.join(cwd_path, 'bin', 'apktool', APK_EDITOR_JAR_NAME)
    
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir} để build lại APK")
        return False
    
    if not os.path.isfile(apk_editor_jar):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} để build lại APK")
        return False
    
    try:
        if os.path.exists(output_apk):
            os.remove(output_apk)
        
        cmd = [
            "java",
            "-jar",
            apk_editor_jar,
            "b",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            apk_src_dir,
            "-o",
            output_apk,
        ]
        
        print(f"\n[OK] Đang build lại {MIUI_SYSTEM_UI_APK_NAME} từ {apk_src_dir} ...")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=output_dir)
        
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            if err:
                print(f"\n[ERROR] Lỗi khi build lại {MIUI_SYSTEM_UI_APK_NAME}: {err}")
            else:
                print(f"\n[ERROR] Lỗi khi build lại {MIUI_SYSTEM_UI_APK_NAME} (exit code {result.returncode})")
            return False
        
        if not os.path.isfile(output_apk):
            print(f"\n[ERROR] Build lại {MIUI_SYSTEM_UI_APK_NAME} thất bại: không tạo được file output")
            return False
        
        print(f"\n[OK] Build lại thành công -> {output_apk}")
        
        # Clean up source directory with robust removal
        try:
            import stat
            from pathlib import Path
            
            def del_rw(target: str) -> None:
                try:
                    os.chmod(target, stat.S_IWRITE)
                except OSError:
                    pass
                os.remove(target)
            
            apk_src_path = Path(apk_src_dir)
            if apk_src_path.exists():
                shutil.rmtree(apk_src_path, onerror=lambda _, fn, __: del_rw(fn))
                
                # Fallback for Windows if still exists
                if apk_src_path.exists() and os.name == "nt":
                    import time
                    time.sleep(0.5)
                    try:
                        subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(apk_src_path)], 
                                     capture_output=True, timeout=10)
                    except Exception:
                        pass
                
                if not apk_src_path.exists():
                    print(f"\n[OK] Đã xóa thư mục source tạm: {apk_src_dir}")
                else:
                    print(f"\n[WARN] Không xóa được thư mục source tạm: {apk_src_dir}")
        except Exception as exc:
            print(f"\n[WARN] Không xóa được thư mục source tạm: {apk_src_dir} - {exc}")
        
        return True
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi build lại {MIUI_SYSTEM_UI_APK_NAME}: {exc}")
        return False


def restore_recompiled_miui_systemui_to_project(project_dir: str, work_dir: str) -> bool:
    """Restore recompiled MiuiSystemUI.apk back to system_ext partition.
    
    Args:
        project_dir: Project root directory
        work_dir: Working directory containing the rebuilt APK
        
    Returns:
        True if successful, False otherwise
    """
    import glob
    
    MIUI_SYSTEM_UI_APK_NAME = "MiuiSystemUI.apk"
    
    rebuilt_apk = os.path.join(work_dir, MIUI_SYSTEM_UI_APK_NAME)
    if not os.path.isfile(rebuilt_apk):
        print(f"\n[ERROR] Không tìm thấy APK đã build lại tại {rebuilt_apk}")
        return False
    
    # Resolve system_ext partition root
    system_ext_direct = os.path.join(project_dir, "system_ext")
    system_ext_nested = os.path.join(system_ext_direct, "system_ext")
    
    if os.path.isdir(system_ext_nested):
        system_ext_root = system_ext_nested
    elif os.path.isdir(system_ext_direct):
        system_ext_root = system_ext_direct
    else:
        print("\n[ERROR] Không tìm thấy partition system_ext để khôi phục MiuiSystemUI.apk")
        return False
    
    # Find original MiuiSystemUI.apk location
    apk_pattern = os.path.join(system_ext_root, "**", MIUI_SYSTEM_UI_APK_NAME)
    apk_candidates = sorted(glob.glob(apk_pattern, recursive=True))
    
    if not apk_candidates:
        print("\n[ERROR] Không tìm thấy đích MiuiSystemUI.apk trong system_ext để ghi đè")
        return False
    
    target_apk = apk_candidates[0]
    try:
        if os.path.exists(target_apk):
            os.remove(target_apk)
        shutil.move(rebuilt_apk, target_apk)
        print(f"\n[OK] Đã di chuyển {MIUI_SYSTEM_UI_APK_NAME} mới build -> {target_apk}")
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi khôi phục {MIUI_SYSTEM_UI_APK_NAME} về system_ext: {exc}")
        return False

def _replace_method_body(file_path: str, method_pattern: str, new_body_lines: list) -> bool:
    """Replace the body of a smali method with new content.
    
    Args:
        file_path: Path to the smali file
        method_pattern: Regex pattern to match the method signature
        new_body_lines: List of strings representing the new method body
        
    Returns:
        True if successful, False otherwise
    """
    import re
    
    if not os.path.isfile(file_path):
        print(f"\n[WARN] Không tìm thấy file: {file_path}")
        return False
    
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        method_start = -1
        method_end = -1
        
        for idx, line in enumerate(lines):
            if method_start == -1:
                if re.search(method_pattern, line):
                    method_start = idx
                continue
            
            if ".end method" in line:
                method_end = idx
                break
        
        if method_start == -1:
            print(f"\n[WARN] Không tìm thấy method cần thay trong {os.path.basename(file_path)}")
            return False
        if method_end == -1:
            print(f"\n[WARN] Không tìm thấy kết thúc method trong {os.path.basename(file_path)}")
            return False
        
        replacement = [lines[method_start]] + new_body_lines + [lines[method_end]]
        lines[method_start:method_end + 1] = replacement
        
        with open(file_path, 'w', encoding='utf-8', errors='ignore') as f:
            f.writelines(lines)
        
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi thay nội dung method trong {os.path.basename(file_path)}: {exc}")
        return False

def _handle_fix_earlier_notification(work_dir: str, settings) -> None:
    """Fix earlier notification in MiuiSystemUI.
    
    This handler patches two smali files:
    1. FoldCoordinator.attach() - make it return immediately
    2. MiuiBaseNotifUtil.shouldSuppressFold()Z - make it always return true
    
    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    MIUI_SYSTEM_UI_SRC_DIR_NAME = "MiuiSystemUI_apk_src"
    
    apk_src_dir = os.path.join(work_dir, MIUI_SYSTEM_UI_SRC_DIR_NAME)
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir} để fix earlier notification")
        return
    
    # Find FoldCoordinator.smali
    fold_coordinator_file = _find_smali(apk_src_dir, "FoldCoordinator.smali")
    if not fold_coordinator_file:
        print("\n[WARN] Không tìm thấy FoldCoordinator.smali")
        fold_coordinator_ok = False
    else:
        # Patch FoldCoordinator.attach()
        fold_coordinator_ok = _replace_method_body(
            fold_coordinator_file,
            r"\.method\s+public\s+final\s+attach\b",
            [
                "\n",
                "    .registers 2\n",
                "\n",
                "    return-void\n",
                "\n",
            ],
        )
        if fold_coordinator_ok:
            print("\n[OK] Đã patch FoldCoordinator.attach")
    
    # Find MiuiBaseNotifUtil.smali
    miui_base_notif_util_file = _find_smali(apk_src_dir, "MiuiBaseNotifUtil.smali")
    if not miui_base_notif_util_file:
        print("\n[WARN] Không tìm thấy MiuiBaseNotifUtil.smali")
        miui_base_notif_ok = False
    else:
        # Patch MiuiBaseNotifUtil.shouldSuppressFold()Z
        miui_base_notif_ok = _replace_method_body(
            miui_base_notif_util_file,
            r"\.method\s+public\s+static\s+shouldSuppressFold\(\)Z",
            [
                "\n",
                "    .registers 1\n",
                "\n",
                "    const/4 v0, 0x1\n",
                "\n",
                "    return v0\n",
                "\n",
            ],
        )
        if miui_base_notif_ok:
            print("\n[OK] Đã patch MiuiBaseNotifUtil.shouldSuppressFold()Z")
    
    # Copy ForceMaxFps.smali from app_root/bin/maxfps/ with SystemUI package descriptor
    _stage_systemui_force_max_fps(apk_src_dir)


def _stage_systemui_force_max_fps(apk_src_dir: str) -> bool:
    """Copy ``bin/maxfps/ForceMaxFps.smali`` into ``MiuiSystemUI_apk_src`` with
    the ``Lcom/android/systemui/util/ForceMaxFps;`` package descriptor so
    Dalvik/ART resolves it cleanly under SystemUI.
    """
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], "bin", "maxfps", "ForceMaxFps.smali"))
    _here = os.path.abspath(__file__)
    candidates.append(os.path.join(os.path.dirname(os.path.dirname(_here)), "bin", "maxfps", "ForceMaxFps.smali"))
    candidates.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_here))), "bin", "maxfps", "ForceMaxFps.smali"))

    maxfps_source = next((p for p in candidates if os.path.isfile(p)), None)
    if maxfps_source is None:
        print(f"\n[WARN] Không tìm thấy ForceMaxFps.smali trong bin/maxfps ({candidates[0]})")
        return False

    maxfps_dest = os.path.join(
        apk_src_dir, "smali", "classes", "com", "android", "systemui", "util", "ForceMaxFps.smali"
    )
    try:
        with open(maxfps_source, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        content = content.replace(
            "Lcom/miui/powerkeeper/utils/ForceMaxFps;",
            "Lcom/android/systemui/util/ForceMaxFps;",
        )
        os.makedirs(os.path.dirname(maxfps_dest), exist_ok=True)
        with open(maxfps_dest, "w", encoding="utf-8") as fh:
            fh.write(content)
        print(f"\n[OK] Đã stage ForceMaxFps.smali (SystemUI) -> {maxfps_dest}")
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi stage ForceMaxFps.smali cho SystemUI: {exc}")
        return False


def _handle_clock_color_style(work_dir: str, settings) -> None:
    """Patch MiuiClock.smali to conditionally apply red color based on Settings.system runtime value.
    
    This injects code that checks Settings.system key "hyperur_clockstyle" AT RUNTIME:
    - If hyperur_clockstyle == 1: Apply red color (0xFFFF453A) to '1' and ':'
    - If hyperur_clockstyle == 0 or missing: Keep original colors
    
    The patch modifies the updateTime()V method to call applyRedColorToOneAndColon()
    which internally checks the Settings.system value and conditionally applies colors.
    
    This allows ROM builds to include the patch while letting users control it via Settings.
    
    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    import re
    import glob
    
    print(f"\n[INFO] Patching MiuiClock.smali for runtime conditional clock colors (Settings.system)...")
    
    MIUI_SYSTEM_UI_SRC_DIR_NAME = "MiuiSystemUI_apk_src"
    
    apk_src_dir = os.path.join(work_dir, MIUI_SYSTEM_UI_SRC_DIR_NAME)
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir} để xử lý clock color style")
        return
    
    # Find MiuiClock.smali
    pattern = os.path.join(apk_src_dir, "**", "MiuiClock.smali")
    candidates = sorted(glob.glob(pattern, recursive=True))
    if not candidates:
        print("\n[WARN] Không tìm thấy MiuiClock.smali trong MiuiSystemUI_apk_src")
        return
    
    clock_file = candidates[0]
    try:
        with open(clock_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        # Find method ".method public [final] updateTime()V" (A15 omits final, A16 includes final)
        method_start = -1
        method_end = -1
        for idx, line in enumerate(lines):
            if method_start == -1:
                if re.search(r"\.method\s+public\s+(?:final\s+)?updateTime\(\)V", line):
                    method_start = idx
                    continue
            if method_start != -1 and ".end method" in line:
                method_end = idx
                break
        
        if method_start == -1 or method_end == -1:
            print(f"\n[WARN] Không tìm thấy method updateTime()V trong {os.path.basename(clock_file)}")
            return
        
        # Check if already patched
        content_str = "".join(lines)
        if "applyRedColorToOneAndColon" in content_str or "hyperur_clockstyle" in content_str:
            print(f"\n[OK] Bỏ qua {os.path.basename(clock_file)}: patch clock_color_style đã tồn tại")
            return
        
        # Find .locals / .registers and bump safely if needed
        locals_patched = False
        for idx in range(method_start + 1, method_end + 1):
            m_reg = re.match(r"^(\s*)\.(locals|registers)\s+(\d+)", lines[idx])
            if m_reg:
                indent, directive, count_str = m_reg.groups()
                count = int(count_str)
                min_count = 10 if directive == "locals" else 11
                if count < min_count:
                    lines[idx] = f"{indent}.{directive} {min_count}\n"
                locals_patched = True
                break
        
        if not locals_patched:
            print("\n[WARN] Không tìm thấy dòng .locals/.registers trong method updateTime()V")
            return
        
        # Find the setText call and replace with conditional call
        settext_re = re.compile(
            r"invoke-virtual\s+\{p0,\s*v0\},\s*Landroid/widget/TextView;->setText\(Ljava/lang/CharSequence;\)V"
        )
        replaced_count = 0
        for idx in range(method_start + 1, method_end + 1):
            if settext_re.search(lines[idx]):
                indent = lines[idx][:len(lines[idx]) - len(lines[idx].lstrip())]
                # Replace with conditional color application
                replacement = [
                    f"{indent}invoke-virtual {{p0, v0}}, Lcom/android/systemui/statusbar/views/MiuiClock;->applyRedColorToOneAndColon(Ljava/lang/String;)Ljava/lang/CharSequence;\n",
                    "\n",
                    f"{indent}move-result-object v2\n",
                    "\n",
                    f"{indent}invoke-virtual {{p0, v2}}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V\n",
                ]
                lines[idx:idx + 1] = replacement
                replaced_count += 1
                method_end += len(replacement) - 1
        
        if replaced_count == 0:
            print("\n[WARN] Không tìm thấy invoke-virtual setText trong method updateTime()V")
            return
        
        # Add the conditional helper method at the end of file
        # This method checks Settings.system hyperur_clockstyle value at runtime
        new_method = [
            "\n",
            ".method public applyRedColorToOneAndColon(Ljava/lang/String;)Ljava/lang/CharSequence;\n",
            "    .locals 9\n",
            "\n",
            "    if-nez p1, :cond_text_ok\n",
            "\n",
            "    return-object p1\n",
            "\n",
            "    :cond_text_ok\n",
            "    # Runtime check: Settings.System.getInt(getContext().getContentResolver(), \"hyperur_clockstyle\", 0)\n",
            "    const/4 v1, 0x0\n",
            "\n",
            "    :try_start_0\n",
            "    invoke-virtual {p0}, Landroid/widget/TextView;->getContext()Landroid/content/Context;\n",
            "\n",
            "    move-result-object v0\n",
            "\n",
            "    if-eqz v0, :cond_check_setting\n",
            "\n",
            "    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;\n",
            "\n",
            "    move-result-object v0\n",
            "\n",
            "    if-eqz v0, :cond_check_setting\n",
            "\n",
            "    const-string v2, \"hyperur_clockstyle\"\n",
            "\n",
            "    const/4 v3, 0x0\n",
            "\n",
            "    invoke-static {v0, v2, v3}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I\n",
            "\n",
            "    move-result v1\n",
            "    :try_end_0\n",
            "    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0\n",
            "\n",
            "    goto :cond_check_setting\n",
            "\n",
            "    :catch_0\n",
            "    move-exception v0\n",
            "\n",
            "    const/4 v1, 0x0\n",
            "\n",
            "    :cond_check_setting\n",
            "    # If hyperur_clockstyle is not 1, return original text\n",
            "    const/4 v8, 0x1\n",
            "\n",
            "    if-ne v1, v8, :return_original\n",
            "\n",
            "    # Setting is 1 - apply red color styling\n",
            "    new-instance v0, Landroid/text/SpannableString;\n",
            "\n",
            "    invoke-direct {v0, p1}, Landroid/text/SpannableString;-><init>(Ljava/lang/CharSequence;)V\n",
            "\n",
            "    # Red color: 0xFFFF453A\n",
            "    const/high16 v2, -0x10000\n",
            "\n",
            "    or-int/lit16 v2, v2, 0x453a\n",
            "\n",
            "    # Span flag (SPAN_EXCLUSIVE_EXCLUSIVE)\n",
            "    const/16 v3, 0x21\n",
            "\n",
            "    # Apply red to colon ':'\n",
            "    const-string v4, \":\"\n",
            "\n",
            "    invoke-virtual {p1, v4}, Ljava/lang/String;->indexOf(Ljava/lang/String;)I\n",
            "\n",
            "    move-result v4\n",
            "\n",
            "    if-ltz v4, :skip_colon\n",
            "\n",
            "    new-instance v5, Landroid/text/style/ForegroundColorSpan;\n",
            "\n",
            "    invoke-direct {v5, v2}, Landroid/text/style/ForegroundColorSpan;-><init>(I)V\n",
            "\n",
            "    add-int/lit8 v6, v4, 0x1\n",
            "\n",
            "    invoke-virtual {v0, v5, v4, v6, v3}, Landroid/text/SpannableString;->setSpan(Ljava/lang/Object;III)V\n",
            "\n",
            "    :skip_colon\n",
            "    # Apply red to first digit if it's '1'\n",
            "    invoke-virtual {p1}, Ljava/lang/String;->length()I\n",
            "\n",
            "    move-result v4\n",
            "\n",
            "    if-lez v4, :skip_first_digit\n",
            "\n",
            "    const/4 v4, 0x0\n",
            "\n",
            "    invoke-virtual {p1, v4}, Ljava/lang/String;->charAt(I)C\n",
            "\n",
            "    move-result v5\n",
            "\n",
            "    const/16 v6, 0x31\n",
            "\n",
            "    if-ne v5, v6, :skip_first_digit\n",
            "\n",
            "    # First char is '1', apply red color\n",
            "    new-instance v5, Landroid/text/style/ForegroundColorSpan;\n",
            "\n",
            "    invoke-direct {v5, v2}, Landroid/text/style/ForegroundColorSpan;-><init>(I)V\n",
            "\n",
            "    const/4 v2, 0x1\n",
            "\n",
            "    invoke-virtual {v0, v5, v4, v2, v3}, Landroid/text/SpannableString;->setSpan(Ljava/lang/Object;III)V\n",
            "\n",
            "    :skip_first_digit\n",
            "    return-object v0\n",
            "\n",
            "    :return_original\n",
            "    # hyperur_clockstyle is 0 or not 1 - return original text without color\n",
            "    return-object p1\n",
            ".end method\n",
        ]
        
        lines.extend(new_method)
        
        with open(clock_file, 'w', encoding='utf-8', errors='ignore') as f:
            f.writelines(lines)
        
        print(f"\n[OK] Đã patch {os.path.basename(clock_file)}: conditional clock_color_style")
        
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi patch clock_color_style: {exc}")


_CLOCK_SECONDS_OBSERVER_SMALI = """.class public final Lcom/android/systemui/statusbar/views/MiuiClock$SecondsObserver;
.super Landroid/database/ContentObserver;


# instance fields
.field private final mClock:Lcom/android/systemui/statusbar/views/MiuiClock;


# direct methods
.method public constructor <init>(Lcom/android/systemui/statusbar/views/MiuiClock;Landroid/os/Handler;)V
    .locals 0

    invoke-direct {p0, p2}, Landroid/database/ContentObserver;-><init>(Landroid/os/Handler;)V

    iput-object p1, p0, Lcom/android/systemui/statusbar/views/MiuiClock$SecondsObserver;->mClock:Lcom/android/systemui/statusbar/views/MiuiClock;

    return-void
.end method


# virtual methods
.method public onChange(Z)V
    .locals 1

    iget-object v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock$SecondsObserver;->mClock:Lcom/android/systemui/statusbar/views/MiuiClock;

    if-eqz v0, :cond_end

    invoke-virtual {v0}, Lcom/android/systemui/statusbar/views/MiuiClock;->onSecondsSettingChanged()V

    :cond_end
    return-void
.end method
"""

_CLOCK_SECONDS_UPDATE_TIME_BLOCK = """    invoke-direct {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->isStatusBarClockSecondsEnabled()Z

    move-result v3

    if-eqz v3, :cond_sec_off

    const/16 v3, 0x10

    if-ne v2, v3, :cond_sec_24

    iget v3, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mAmPmStyle:I

    if-eqz v3, :cond_sec_24

    const-string v3, "h:mm:ss"

    invoke-virtual {v0, v1, v3}, Lmiuix/pickerwidget/date/Calendar;->format(Landroid/content/Context;Ljava/lang/CharSequence;)Ljava/lang/String;

    move-result-object v0

    goto :goto_3

    :cond_sec_24
    invoke-virtual {v0}, Lmiuix/pickerwidget/date/Calendar;->getTimeInMillis()J

    move-result-wide v3

    or-int/lit8 v0, v2, 0xe

    invoke-static {v1, v3, v4, v0}, Lmiuix/pickerwidget/date/DateUtils;->formatDateTime(Landroid/content/Context;JI)Ljava/lang/String;

    move-result-object v0

    goto :goto_3

    :cond_sec_off
"""

_CLOCK_SECONDS_IS_MAIN_BY_ID = """
.method private isMainClockView()Z
    .locals 2

    invoke-virtual {p0}, Landroid/view/View;->getId()I

    move-result v0

    const v1, __CLOCK_ID__

    if-ne v0, v1, :cond_not_main

    const/4 v0, 0x1

    return v0

    :cond_not_main
    const/4 v0, 0x0

    return v0
.end method
"""

_CLOCK_SECONDS_IS_MAIN_BY_LOOKUP = """
.method private isMainClockView()Z
    .locals 4

    :try_start_id
    invoke-virtual {p0}, Landroid/widget/TextView;->getContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_not_main

    invoke-virtual {v0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    if-eqz v1, :cond_not_main

    const-string v2, "clock"

    const-string v3, "id"

    invoke-virtual {v0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v1, v2, v3, v0}, Landroid/content/res/Resources;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I

    move-result v1
    :try_end_id
    .catch Ljava/lang/Exception; {:try_start_id .. :try_end_id} :catch_id

    if-eqz v1, :cond_not_main

    invoke-virtual {p0}, Landroid/view/View;->getId()I

    move-result v0

    if-ne v0, v1, :cond_not_main

    const/4 v0, 0x1

    return v0

    :catch_id
    move-exception v0

    :cond_not_main
    const/4 v0, 0x0

    return v0
.end method
"""

_CLOCK_SECONDS_HELPERS = """
.method private isStatusBarClockSecondsEnabled()Z
    .locals 4

    invoke-direct {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->isMainClockView()Z

    move-result v0

    if-eqz v0, :cond_sec_disabled

    :try_start_sec
    invoke-virtual {p0}, Landroid/widget/TextView;->getContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_sec_disabled

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    if-eqz v0, :cond_sec_disabled

    const-string v1, "status_bar_clock_seconds"

    const/4 v2, 0x0

    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v0
    :try_end_sec
    .catch Ljava/lang/Exception; {:try_start_sec .. :try_end_sec} :catch_sec

    if-eqz v0, :cond_sec_disabled

    const/4 v0, 0x1

    return v0

    :catch_sec
    move-exception v0

    :cond_sec_disabled
    const/4 v0, 0x0

    return v0
.end method

.method public startClockSecondsIfNeeded()V
    .locals 5

    invoke-direct {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->isMainClockView()Z

    move-result v0

    if-nez v0, :cond_is_main

    return-void

    :cond_is_main
    iget-object v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mSecondsObserver:Landroid/database/ContentObserver;

    if-nez v0, :cond_obs_ready

    :try_start_reg
    invoke-virtual {p0}, Landroid/widget/TextView;->getContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_obs_ready

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    if-eqz v0, :cond_obs_ready

    const-string v1, "status_bar_clock_seconds"

    invoke-static {v1}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v1

    if-eqz v1, :cond_obs_ready

    new-instance v2, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v3

    invoke-direct {v2, v3}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    new-instance v3, Lcom/android/systemui/statusbar/views/MiuiClock$SecondsObserver;

    invoke-direct {v3, p0, v2}, Lcom/android/systemui/statusbar/views/MiuiClock$SecondsObserver;-><init>(Lcom/android/systemui/statusbar/views/MiuiClock;Landroid/os/Handler;)V

    const/4 v4, 0x0

    invoke-virtual {v0, v1, v4, v3}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    const-string v1, "status_bar_clock_date"

    invoke-static {v1}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v1

    if-eqz v1, :cond_save_obs

    invoke-virtual {v0, v1, v4, v3}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    :cond_save_obs
    iput-object v3, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mSecondsObserver:Landroid/database/ContentObserver;
    :try_end_reg
    .catch Ljava/lang/Exception; {:try_start_reg .. :try_end_reg} :catch_reg

    goto :cond_obs_ready

    :catch_reg
    move-exception v0

    :cond_obs_ready
    invoke-virtual {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->onSecondsSettingChanged()V

    return-void
.end method

.method private isStatusBarClockDateEnabled()Z
    .locals 4

    invoke-direct {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->isMainClockView()Z

    move-result v0

    if-eqz v0, :cond_date_disabled

    :try_start_date
    invoke-virtual {p0}, Landroid/widget/TextView;->getContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_date_disabled

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    if-eqz v0, :cond_date_disabled

    const-string v1, "status_bar_clock_date"

    const/4 v2, 0x0

    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v0
    :try_end_date
    .catch Ljava/lang/Exception; {:try_start_date .. :try_end_date} :catch_date

    if-eqz v0, :cond_date_disabled

    const/4 v0, 0x1

    return v0

    :catch_date
    move-exception v0

    :cond_date_disabled
    const/4 v0, 0x0

    return v0
.end method

.method private appendClockDateIfNeeded(Ljava/lang/String;)Ljava/lang/String;
    .locals 4

    if-eqz p1, :cond_date_ret

    iget v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mClockMode:I

    if-nez v0, :cond_date_ret

    invoke-direct {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->isStatusBarClockDateEnabled()Z

    move-result v0

    if-eqz v0, :cond_date_ret

    iget-object v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mMiuiStatusBarClockController:Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;

    if-eqz v0, :cond_date_ret

    iget-object v1, v0, Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;->mCalendar:Lmiuix/pickerwidget/date/Calendar;

    if-eqz v1, :cond_date_ret

    invoke-virtual {p0}, Landroid/widget/TextView;->getContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_date_ret

    :try_start_date_fmt
    const-string v2, "dd/MM"

    invoke-virtual {v1, v0, v2}, Lmiuix/pickerwidget/date/Calendar;->format(Landroid/content/Context;Ljava/lang/CharSequence;)Ljava/lang/String;

    move-result-object v1
    :try_end_date_fmt
    .catch Ljava/lang/Exception; {:try_start_date_fmt .. :try_end_date_fmt} :catch_date_fmt

    if-eqz v1, :cond_date_ret

    new-instance v2, Ljava/lang/StringBuilder;

    invoke-direct {v2, p1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    const-string v3, " | "

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    return-object p1

    :catch_date_fmt
    move-exception v0

    :cond_date_ret
    return-object p1
.end method

.method public stopClockSeconds()V
    .locals 3

    invoke-virtual {p0, p0}, Landroid/view/View;->removeCallbacks(Ljava/lang/Runnable;)Z

    iget-object v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mSecondsObserver:Landroid/database/ContentObserver;

    if-eqz v0, :cond_stop_done

    const/4 v1, 0x0

    iput-object v1, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mSecondsObserver:Landroid/database/ContentObserver;

    :try_start_unreg
    invoke-virtual {p0}, Landroid/widget/TextView;->getContext()Landroid/content/Context;

    move-result-object v1

    if-eqz v1, :cond_stop_done

    invoke-virtual {v1}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    if-eqz v1, :cond_stop_done

    invoke-virtual {v1, v0}, Landroid/content/ContentResolver;->unregisterContentObserver(Landroid/database/ContentObserver;)V
    :try_end_unreg
    .catch Ljava/lang/Exception; {:try_start_unreg .. :try_end_unreg} :catch_unreg

    goto :cond_stop_done

    :catch_unreg
    move-exception v0

    :cond_stop_done
    return-void
.end method

.method public onSecondsSettingChanged()V
    .locals 6

    invoke-virtual {p0, p0}, Landroid/view/View;->removeCallbacks(Ljava/lang/Runnable;)Z

    iget-boolean v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mAttached:Z

    if-nez v0, :cond_attached_ok

    return-void

    :cond_attached_ok
    invoke-static {}, Ljava/lang/System;->currentTimeMillis()J

    move-result-wide v4

    iget-object v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mMiuiStatusBarClockController:Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;

    if-eqz v0, :cond_do_update

    iget-object v1, v0, Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;->mCalendar:Lmiuix/pickerwidget/date/Calendar;

    if-eqz v1, :cond_do_update

    iget-boolean v0, v0, Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;->mDemoMode:Z

    if-nez v0, :cond_do_update

    invoke-virtual {v1, v4, v5}, Lmiuix/pickerwidget/date/Calendar;->setTimeInMillis(J)V

    :cond_do_update
    invoke-virtual {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->updateTime()V

    invoke-direct {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->isStatusBarClockSecondsEnabled()Z

    move-result v0

    if-eqz v0, :cond_osc_end

    const-wide/16 v2, 0x3e8

    rem-long v0, v4, v2

    sub-long v0, v2, v0

    invoke-virtual {p0, p0, v0, v1}, Landroid/view/View;->postDelayed(Ljava/lang/Runnable;J)Z

    :cond_osc_end
    return-void
.end method

.method public final run()V
    .locals 6

    iget-boolean v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mAttached:Z

    if-eqz v0, :cond_run_end

    invoke-direct {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->isStatusBarClockSecondsEnabled()Z

    move-result v0

    if-nez v0, :cond_run_enabled

    invoke-virtual {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->updateTime()V

    return-void

    :cond_run_enabled
    invoke-static {}, Ljava/lang/System;->currentTimeMillis()J

    move-result-wide v4

    invoke-virtual {p0}, Landroid/view/View;->isShown()Z

    move-result v0

    if-eqz v0, :cond_run_post

    iget-object v0, p0, Lcom/android/systemui/statusbar/views/MiuiClock;->mMiuiStatusBarClockController:Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;

    if-eqz v0, :cond_run_upd

    iget-object v1, v0, Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;->mCalendar:Lmiuix/pickerwidget/date/Calendar;

    if-eqz v1, :cond_run_upd

    iget-boolean v0, v0, Lcom/android/systemui/statusbar/policy/MiuiStatusBarClockController;->mDemoMode:Z

    if-nez v0, :cond_run_upd

    invoke-virtual {v1, v4, v5}, Lmiuix/pickerwidget/date/Calendar;->setTimeInMillis(J)V

    :cond_run_upd
    invoke-virtual {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->updateTime()V

    :cond_run_post
    const-wide/16 v2, 0x3e8

    rem-long v0, v4, v2

    sub-long v0, v2, v0

    invoke-virtual {p0, p0, v0, v1}, Landroid/view/View;->postDelayed(Ljava/lang/Runnable;J)Z

    :cond_run_end
    return-void
.end method
"""


def _resolve_systemui_clock_id(apk_src_dir: str):
    """Return the ``@id/clock`` hex string (e.g. ``0x7f0b029d``) from public.xml, or None."""
    import re
    candidates = [
        os.path.join(apk_src_dir, "resources", "package_1", "res", "values", "public.xml"),
        os.path.join(apk_src_dir, "res", "values", "public.xml"),
    ]
    for pub in candidates:
        if not os.path.isfile(pub):
            continue
        try:
            with open(pub, "r", encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
        except Exception:
            continue
        for tag in re.findall(r"<public\b[^>]*>", text):
            if re.search(r'\btype="id"', tag) and re.search(r'\bname="clock"', tag):
                m = re.search(r'\bid="(0x[0-9a-fA-F]+)"', tag)
                if m:
                    return m.group(1).lower()
    return None


def _handle_clock_seconds(work_dir: str, settings) -> None:
    """Patch MiuiClock.smali to show seconds and/or date on the status bar clock (A15 & A16).

    Runtime-controlled independently by ``Settings.System`` keys:
      * ``status_bar_clock_seconds`` (0 = off, 1 = on) -> ticks every second
      * ``status_bar_clock_date`` (0 = off, 1 = on) -> appends `` | dd/MM``
    Only the main status bar ``@id/clock`` view is affected; a ContentObserver
    listens to both URIs and re-evaluates immediately when toggled.
    ``@id/clock`` is resolved from public.xml at patch time, falling back to
    ``Resources.getIdentifier("clock", "id", pkg)`` at runtime.
    """
    import re
    import glob

    print("\n[INFO] Patching MiuiClock.smali for status bar clock seconds & date...")

    apk_src_dir = os.path.join(work_dir, "MiuiSystemUI_apk_src")
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir} để xử lý clock seconds")
        return

    candidates = sorted(glob.glob(os.path.join(apk_src_dir, "**", "MiuiClock.smali"), recursive=True))
    if not candidates:
        print("\n[WARN] Không tìm thấy MiuiClock.smali trong MiuiSystemUI_apk_src")
        return
    clock_file = candidates[0]

    # Companion ContentObserver class (always ensure it exists)
    observer_file = os.path.join(os.path.dirname(clock_file), "MiuiClock$SecondsObserver.smali")
    try:
        with open(observer_file, "w", encoding="utf-8") as fh:
            fh.write(_CLOCK_SECONDS_OBSERVER_SMALI)
    except Exception as exc:
        print(f"\n[ERROR] Không ghi được {os.path.basename(observer_file)}: {exc}")
        return

    try:
        with open(clock_file, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()

        if "status_bar_clock_seconds" in content or "onSecondsSettingChanged" in content:
            print("\n[OK] Bỏ qua MiuiClock.smali: patch clock_seconds đã tồn tại")
            return

        def _method_span(text, sig_regex):
            m = re.search(sig_regex, text)
            if not m:
                return None
            end = text.find(".end method", m.end())
            if end == -1:
                return None
            return m.start(), end

        # 1. Hook updateTime()V
        span = _method_span(content, r"\.method\s+public\s+(?:final\s+)?updateTime\(\)V")
        if span is None:
            print("\n[WARN] Không tìm thấy method updateTime()V")
            return
        body = content[span[0]:span[1]]
        amp = re.search(r"^[^\n]*Lcom/android/systemui/statusbar/views/MiuiClock;->mAmPmStyle:I", body, re.MULTILINE)
        goto3 = re.search(r"^[ \t]*:goto_3\r?\n", body, re.MULTILINE)
        if amp is None or goto3 is None:
            print("\n[WARN] updateTime()V không có điểm chèn mAmPmStyle/:goto_3 tương thích")
            return
        new_body = body[:amp.start()] + _CLOCK_SECONDS_UPDATE_TIME_BLOCK + "\n" + body[amp.start():]
        goto3_after = re.search(r"^[ \t]*:goto_3\r?\n", new_body, re.MULTILINE)
        new_body = (
            new_body[:goto3_after.end()]
            + "    invoke-direct {p0, v0}, Lcom/android/systemui/statusbar/views/MiuiClock;->appendClockDateIfNeeded(Ljava/lang/String;)Ljava/lang/String;\n"
            + "\n"
            + "    move-result-object v0\n\n"
            + new_body[goto3_after.end():]
        )

        def _bump(m):
            directive, count = m.group(2), int(m.group(3))
            minimum = 9 if directive == "locals" else 10
            return f"{m.group(1)}.{directive} {max(count, minimum)}"
        new_body = re.sub(r"^(\s*)\.(locals|registers)\s+(\d+)", _bump, new_body, count=1, flags=re.MULTILINE)
        content = content[:span[0]] + new_body + content[span[1]:]

        # 2. Hook onAttachedToWindow()V
        span = _method_span(content, r"\.method\s+public\s+(?:final\s+)?onAttachedToWindow\(\)V")
        if span is None:
            print("\n[WARN] Không tìm thấy method onAttachedToWindow()V")
            return
        body = content[span[0]:span[1]]
        upd_line = "invoke-virtual {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->updateTime()V"
        idx = body.find(upd_line)
        if idx == -1:
            print("\n[WARN] onAttachedToWindow()V không gọi updateTime()")
            return
        idx += len(upd_line)
        body = (body[:idx]
                + "\n\n    invoke-virtual {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->startClockSecondsIfNeeded()V"
                + body[idx:])
        content = content[:span[0]] + body + content[span[1]:]

        # 3. Hook onDetachedFromWindow()V
        span = _method_span(content, r"\.method\s+public\s+(?:final\s+)?onDetachedFromWindow\(\)V")
        if span is None:
            print("\n[WARN] Không tìm thấy method onDetachedFromWindow()V")
            return
        body = content[span[0]:span[1]]
        sup_line = "invoke-super {p0}, Landroid/widget/TextView;->onDetachedFromWindow()V"
        idx = body.find(sup_line)
        if idx == -1:
            print("\n[WARN] onDetachedFromWindow()V không gọi super")
            return
        idx += len(sup_line)
        body = (body[:idx]
                + "\n\n    invoke-virtual {p0}, Lcom/android/systemui/statusbar/views/MiuiClock;->stopClockSeconds()V"
                + body[idx:])
        content = content[:span[0]] + body + content[span[1]:]

        # 4. Interface + field
        if ".implements Ljava/lang/Runnable;" not in content:
            if "# interfaces\n" in content:
                content = content.replace("# interfaces\n", "# interfaces\n.implements Ljava/lang/Runnable;\n", 1)
            else:
                content = re.sub(r"(\.source[^\n]*\n)", r"\1\n# interfaces\n.implements Ljava/lang/Runnable;\n", content, count=1)
        field_line = ".field private mSecondsObserver:Landroid/database/ContentObserver;\n"
        if "mSecondsObserver" not in content:
            if "# instance fields\n" in content:
                content = content.replace("# instance fields\n", "# instance fields\n" + field_line + "\n", 1)
            else:
                content = re.sub(r"(\n# direct methods)", "\n# instance fields\n" + field_line + r"\1", content, count=1)

        # 5. Helper methods
        clock_id = _resolve_systemui_clock_id(apk_src_dir)
        if clock_id:
            is_main = _CLOCK_SECONDS_IS_MAIN_BY_ID.replace("__CLOCK_ID__", clock_id)
            print(f"\n[OK] @id/clock = {clock_id} (từ public.xml)")
        else:
            is_main = _CLOCK_SECONDS_IS_MAIN_BY_LOOKUP
            print("\n[INFO] Không đọc được @id/clock từ public.xml, dùng getIdentifier() lúc runtime")
        if not content.endswith("\n"):
            content += "\n"
        content += is_main + _CLOCK_SECONDS_HELPERS

        with open(clock_file, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(content)
        print(f"\n[OK] Đã patch {os.path.basename(clock_file)}: clock_seconds (status_bar_clock_seconds)")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi patch clock_seconds: {exc}")


def export_and_decompile_setting(project_dir: str, work_dir: str = None) -> None:
    """Export Settings.apk từ system_ext và decompile bằng APKEditor.jar.
    
    Args:
        project_dir: Thư mục project (chứa system_ext unpacked)
        work_dir: Nơi sẽ chứa Settings.apk mới và thư mục source đã decompile
    """
    SETTINGS_APK_NAME = "Settings.apk"
    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir)
    
    print("\n[INFO] Đang export + decompile Settings.apk...")
    
    dest_dir = work_dir or project_dir
    
    # Resolve system_ext partition root
    system_ext_direct = os.path.join(project_dir, "system_ext")
    system_ext_nested = os.path.join(system_ext_direct, "system_ext")
    
    if os.path.isdir(system_ext_nested):
        system_ext_root = system_ext_nested
    elif os.path.isdir(system_ext_direct):
        system_ext_root = system_ext_direct
    else:
        print("\n[ERROR] Không tìm thấy partition system_ext để xử lý Settings.apk")
        return
    
    # Find Settings.apk
    apk_pattern = os.path.join(system_ext_root, "**", SETTINGS_APK_NAME)
    apk_candidates = sorted(glob.glob(apk_pattern, recursive=True))
    
    if not apk_candidates:
        print("\n[ERROR] Không tìm thấy Settings.apk trong system_ext sau khi unpack")
        return
    
    src_apk = apk_candidates[0]
    dest_apk = os.path.join(dest_dir, SETTINGS_APK_NAME)
    dest_apk_src = os.path.join(dest_dir, SETTINGS_APK_SRC_DIR_NAME)
    apk_editor_src = os.path.join(cwd_path, 'bin', 'apktool', APK_EDITOR_JAR_NAME)
    apk_editor_dst = os.path.join(dest_dir, APK_EDITOR_JAR_NAME)
    
    print(f"\n[OK] Tìm thấy {SETTINGS_APK_NAME}: {src_apk}")
    
    # Copy APK to work directory
    try:
        if os.path.exists(dest_apk):
            os.remove(dest_apk)
        shutil.copy2(src_apk, dest_apk)
        print(f"\n[OK] Đã xuất {SETTINGS_APK_NAME} -> {dest_apk}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi xuất {SETTINGS_APK_NAME}: {exc}")
        return
    
    # Copy APKEditor.jar
    if not os.path.isfile(apk_editor_src):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_src}")
        return
    
    try:
        if os.path.exists(apk_editor_dst):
            os.remove(apk_editor_dst)
        shutil.copy2(apk_editor_src, apk_editor_dst)
        print(f"\n[OK] Đã copy {APK_EDITOR_JAR_NAME} -> {apk_editor_dst}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi copy {APK_EDITOR_JAR_NAME}: {exc}")
        return
    
    # Decompile APK
    try:
        if os.path.exists(dest_apk_src):
            shutil.rmtree(dest_apk_src)
        
        cmd = [
            "java",
            "-jar",
            apk_editor_dst,
            "d",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            dest_apk,
            "-o",
            dest_apk_src,
        ]
        print(f"\n[OK] Đang decompile {SETTINGS_APK_NAME} -> {dest_apk_src} ...")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=dest_dir)
        
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            if err:
                print(f"\n[ERROR] Lỗi khi decompile {SETTINGS_APK_NAME}: {err}")
            else:
                print(f"\n[ERROR] Lỗi khi decompile {SETTINGS_APK_NAME} (exit code {result.returncode})")
            return
        
        if os.path.isdir(dest_apk_src):
            print(f"\n[OK] Đã decompile xong {SETTINGS_APK_NAME}")
        else:
            print(f"\n[WARN] Lệnh decompile đã chạy nhưng không tạo thư mục {dest_apk_src}")
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi decompile {SETTINGS_APK_NAME}: {exc}")


def export_and_decompile_provision(project_dir: str, work_dir: str = None) -> bool:
    """Export Provision.apk từ system_ext và decompile bằng APKEditor.jar.
    
    Args:
        project_dir: Thư mục project (chứa system_ext unpacked)
        work_dir: Nơi sẽ chứa Provision.apk mới và thư mục source đã decompile
        
    Returns:
        True nếu thành công, False nếu thất bại
    """
    PROVISION_APK_NAME = "Provision.apk"
    PROVISION_APK_SRC_DIR_NAME = "Provision_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir)
    
    print("\n[INFO] Đang export + decompile Provision.apk...")
    
    dest_dir = work_dir or project_dir
    
    # Resolve system_ext partition root
    system_ext_direct = os.path.join(project_dir, "system_ext")
    system_ext_nested = os.path.join(system_ext_direct, "system_ext")
    
    if os.path.isdir(system_ext_nested):
        system_ext_root = system_ext_nested
    elif os.path.isdir(system_ext_direct):
        system_ext_root = system_ext_direct
    else:
        print("\n[ERROR] Không tìm thấy partition system_ext để xử lý Provision.apk")
        return False
    
    # Find Provision.apk
    apk_pattern = os.path.join(system_ext_root, "**", PROVISION_APK_NAME)
    apk_candidates = sorted(glob.glob(apk_pattern, recursive=True))
    
    if not apk_candidates:
        print("\n[ERROR] Không tìm thấy Provision.apk trong system_ext sau khi unpack")
        return False
    
    src_apk = apk_candidates[0]
    dest_apk = os.path.join(dest_dir, PROVISION_APK_NAME)
    dest_apk_src = os.path.join(dest_dir, PROVISION_APK_SRC_DIR_NAME)
    apk_editor_src = os.path.join(cwd_path, 'bin', 'apktool', APK_EDITOR_JAR_NAME)
    apk_editor_dst = os.path.join(dest_dir, APK_EDITOR_JAR_NAME)
    
    print(f"\n[OK] Tìm thấy {PROVISION_APK_NAME}: {src_apk}")
    
    # Copy APK to work directory
    try:
        if os.path.exists(dest_apk):
            os.remove(dest_apk)
        shutil.copy2(src_apk, dest_apk)
        print(f"\n[OK] Đã xuất {PROVISION_APK_NAME} -> {dest_apk}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi xuất {PROVISION_APK_NAME}: {exc}")
        return False
    
    # Copy APKEditor.jar
    if not os.path.isfile(apk_editor_src):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_src}")
        return False
    
    try:
        if os.path.exists(apk_editor_dst):
            os.remove(apk_editor_dst)
        shutil.copy2(apk_editor_src, apk_editor_dst)
        print(f"\n[OK] Đã copy {APK_EDITOR_JAR_NAME} -> {apk_editor_dst}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi copy {APK_EDITOR_JAR_NAME}: {exc}")
        return False
    
    # Decompile APK
    try:
        if os.path.exists(dest_apk_src):
            shutil.rmtree(dest_apk_src)
        
        cmd = [
            "java",
            "-jar",
            apk_editor_dst,
            "d",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            dest_apk,
            "-o",
            dest_apk_src,
        ]
        print(f"\n[OK] Đang decompile {PROVISION_APK_NAME} -> {dest_apk_src} ...")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=dest_dir)
        
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            if err:
                print(f"\n[ERROR] Lỗi khi decompile {PROVISION_APK_NAME}: {err}")
            else:
                print(f"\n[ERROR] Lỗi khi decompile {PROVISION_APK_NAME} (exit code {result.returncode})")
            return False
        
        if os.path.isdir(dest_apk_src):
            print(f"\n[OK] Đã decompile xong {PROVISION_APK_NAME}")
            return True
        else:
            print(f"\n[WARN] Lệnh decompile đã chạy nhưng không tạo thư mục {dest_apk_src}")
            return False
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi decompile {PROVISION_APK_NAME}: {exc}")
        return False


def export_and_decompile_powerkeeper(project_dir: str, work_dir: str = None) -> bool:
    """Export PowerKeeper.apk từ system hoặc system_ext và decompile bằng APKEditor.jar.

    PowerKeeper.apk is searched in both the ``system`` and ``system_ext``
    partitions (system first, then system_ext) because the partition
    layout differs between HyperOS versions and ROM sources.

    Args:
        project_dir: Thư mục project (chứa system/system_ext unpacked)
        work_dir: Nơi sẽ chứa PowerKeeper.apk mới và thư mục source đã decompile

    Returns:
        True nếu thành công, False nếu thất bại
    """
    POWERKEEPER_APK_NAME = "PowerKeeper.apk"
    POWERKEEPER_APK_SRC_DIR_NAME = "PowerKeeper_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir)

    print("\n[INFO] Đang export + decompile PowerKeeper.apk...")

    dest_dir = work_dir or project_dir

    # PowerKeeper can live in either the ``system`` partition (older
    # HyperOS / stock MIUI layout) or the ``system_ext`` partition
    # (newer HyperOS split-system layout). Build an ordered list of
    # candidate roots covering both nested (``<part>/<part>``) and direct
    # (``<part>``) layouts for each partition, then search them in turn.
    partition_roots = []
    for part in ("system", "system_ext"):
        for root in (
            os.path.join(project_dir, part, part),
            os.path.join(project_dir, part),
        ):
            if os.path.isdir(root) and root not in partition_roots:
                partition_roots.append(root)

    if not partition_roots:
        print("\n[ERROR] Không tìm thấy partition system/system_ext để xử lý PowerKeeper.apk")
        return False

    # Find PowerKeeper.apk across the candidate roots.
    src_apk = None
    for root in partition_roots:
        apk_pattern = os.path.join(root, "**", POWERKEEPER_APK_NAME)
        apk_candidates = sorted(glob.glob(apk_pattern, recursive=True))
        if apk_candidates:
            src_apk = apk_candidates[0]
            break

    if src_apk is None:
        print(f"\n[ERROR] Không tìm thấy {POWERKEEPER_APK_NAME} trong system hoặc system_ext sau khi unpack")
        return False

    dest_apk = os.path.join(dest_dir, POWERKEEPER_APK_NAME)
    dest_apk_src = os.path.join(dest_dir, POWERKEEPER_APK_SRC_DIR_NAME)
    apk_editor_src = os.path.join(cwd_path, 'bin', 'apktool', APK_EDITOR_JAR_NAME)
    apk_editor_dst = os.path.join(dest_dir, APK_EDITOR_JAR_NAME)

    print(f"\n[OK] Tìm thấy {POWERKEEPER_APK_NAME}: {src_apk}")

    # Copy APK to work directory
    try:
        if os.path.exists(dest_apk):
            os.remove(dest_apk)
        shutil.copy2(src_apk, dest_apk)
        print(f"\n[OK] Đã xuất {POWERKEEPER_APK_NAME} -> {dest_apk}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi xuất {POWERKEEPER_APK_NAME}: {exc}")
        return False

    # Copy APKEditor.jar
    if not os.path.isfile(apk_editor_src):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_src}")
        return False

    try:
        if os.path.exists(apk_editor_dst):
            os.remove(apk_editor_dst)
        shutil.copy2(apk_editor_src, apk_editor_dst)
        print(f"\n[OK] Đã copy {APK_EDITOR_JAR_NAME} -> {apk_editor_dst}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi copy {APK_EDITOR_JAR_NAME}: {exc}")
        return False

    # Decompile APK
    try:
        if os.path.exists(dest_apk_src):
            shutil.rmtree(dest_apk_src)

        cmd = [
            "java",
            "-jar",
            apk_editor_dst,
            "d",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            dest_apk,
            "-o",
            dest_apk_src,
        ]
        print(f"\n[OK] Đang decompile {POWERKEEPER_APK_NAME} -> {dest_apk_src} ...")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=dest_dir)

        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            if err:
                print(f"\n[ERROR] Lỗi khi decompile {POWERKEEPER_APK_NAME}: {err}")
            else:
                print(f"\n[ERROR] Lỗi khi decompile {POWERKEEPER_APK_NAME} (exit code {result.returncode})")
            return False

        if os.path.isdir(dest_apk_src):
            print(f"\n[OK] Đã decompile xong {POWERKEEPER_APK_NAME}")
            return True
        else:
            print(f"\n[WARN] Lệnh decompile đã chạy nhưng không tạo thư mục {dest_apk_src}")
            return False
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi decompile {POWERKEEPER_APK_NAME}: {exc}")
        return False

def recompile_powerkeeper_apk(work_dir: str, project_dir: str = None) -> bool:
    """Rebuild PowerKeeper.apk from decompiled source directory.

    This function recompiles the PowerKeeper.apk from the PowerKeeper_apk_src
    directory using APKEditor.jar, then removes the source directory after
    successful build.

    Args:
        work_dir: Working directory containing PowerKeeper_apk_src and APKEditor.jar
        project_dir: Project directory to read SDK version (defaults to work_dir)

    Returns:
        True if recompilation successful, False otherwise
    """
    import subprocess
    import shutil

    POWERKEEPER_APK_NAME = "PowerKeeper.apk"
    POWERKEEPER_APK_SRC_DIR_NAME = "PowerKeeper_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir or work_dir)

    print("\n[INFO] Đang recompile PowerKeeper.apk...")

    apk_src_dir = os.path.join(work_dir, POWERKEEPER_APK_SRC_DIR_NAME)
    output_apk = os.path.join(work_dir, POWERKEEPER_APK_NAME)

    # Find APKEditor.jar - check work_dir first, then cwd_path
    apk_editor_jar = os.path.join(work_dir, APK_EDITOR_JAR_NAME)
    if not os.path.isfile(apk_editor_jar):
        apk_editor_jar = os.path.join(cwd_path, 'bin', 'apktool', APK_EDITOR_JAR_NAME)

    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir} để build lại APK")
        return False

    if not os.path.isfile(apk_editor_jar):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_jar}")
        return False

    try:
        if os.path.exists(output_apk):
            os.remove(output_apk)

        cmd = [
            "java",
            "-jar",
            apk_editor_jar,
            "b",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            apk_src_dir,
            "-o",
            output_apk,
        ]

        print(f"\n[INFO] Đang build lại {POWERKEEPER_APK_NAME} từ {POWERKEEPER_APK_SRC_DIR_NAME}...")
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            cwd=work_dir
        )

        if not os.path.isfile(output_apk):
            print(f"\n[ERROR] Build lại thất bại: không tạo được file output")
            return False

        print(f"\n[OK] Build lại thành công -> {output_apk}")

        # Remove source directory after successful build
        try:
            shutil.rmtree(apk_src_dir, ignore_errors=True)
            print(f"\n[OK] Đã xóa thư mục source tạm: {apk_src_dir}")
        except Exception:
            print(f"\n[WARN] Không xóa được thư mục source tạm: {apk_src_dir}")

        return True

    except subprocess.CalledProcessError as exc:
        err = (exc.stderr or exc.stdout or "").strip()
        if err:
            print(f"\n[ERROR] Lỗi khi build lại {POWERKEEPER_APK_NAME}: {err}")
        else:
            print(f"\n[ERROR] Lỗi khi build lại {POWERKEEPER_APK_NAME} (exit code {exc.returncode})")
        return False

    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False

    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi build lại {POWERKEEPER_APK_NAME}: {exc}")
        return False


def restore_recompiled_powerkeeper_to_project(project_dir: str, work_dir: str) -> bool:
    """Move the newly built PowerKeeper.apk back into its source partition.

    This function takes the recompiled PowerKeeper.apk from work_dir and moves
    it back to its original location. The original location is searched in
    both the ``system`` and ``system_ext`` partitions (each with both
    nested and direct layouts) because the partition layout differs
    between HyperOS versions and ROM sources.

    Args:
        project_dir: Project directory containing partition folders (system, system_ext, etc.)
        work_dir: Working directory where the rebuilt PowerKeeper.apk is located

    Returns:
        True if restore successful, False otherwise
    """
    import shutil
    import glob

    POWERKEEPER_APK_NAME = "PowerKeeper.apk"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"

    rebuilt_apk = os.path.join(work_dir, POWERKEEPER_APK_NAME)
    apk_editor_in_workdir = os.path.join(work_dir, APK_EDITOR_JAR_NAME)

    if not os.path.isfile(rebuilt_apk):
        print(f"\n[ERROR] Không tìm thấy APK đã build lại tại {rebuilt_apk}")
        return False

    # PowerKeeper can live in either ``system`` (older layout) or
    # ``system_ext`` (newer split-system layout). Build an ordered list
    # of candidate roots covering both nested (``<part>/<part>``) and
    # direct (``<part>``) layouts for each partition.
    partition_roots = []
    for part in ("system", "system_ext"):
        for root in (
            os.path.join(project_dir, part, part),
            os.path.join(project_dir, part),
        ):
            if os.path.isdir(root) and root not in partition_roots:
                partition_roots.append(root)

    if not partition_roots:
        print(f"\n[ERROR] Không tìm thấy partition system/system_ext để khôi phục {POWERKEEPER_APK_NAME}")
        return False

    # Find PowerKeeper.apk across the candidate roots.
    target_apk = None
    for root in partition_roots:
        pattern = os.path.join(root, "**", POWERKEEPER_APK_NAME)
        apk_candidates = sorted(glob.glob(pattern, recursive=True))
        if apk_candidates:
            target_apk = apk_candidates[0]
            break

    if target_apk is None:
        print(f"\n[ERROR] Không tìm thấy đích {POWERKEEPER_APK_NAME} trong system hoặc system_ext để ghi đè")
        return False

    try:
        # Remove old apk if exists
        if os.path.exists(target_apk):
            try:
                os.remove(target_apk)
            except Exception:
                pass

        # Move rebuilt apk to target location
        shutil.move(rebuilt_apk, target_apk)
        print(f"\n[OK] Đã di chuyển {POWERKEEPER_APK_NAME} mới build -> {target_apk}")

        # Clean up APKEditor.jar if exists in work_dir
        if os.path.exists(apk_editor_in_workdir):
            try:
                os.remove(apk_editor_in_workdir)
                print(f"\n[OK] Đã xóa file tạm: {apk_editor_in_workdir}")
            except Exception:
                print(f"\n[WARN] Không xóa được file tạm: {apk_editor_in_workdir}")

        return True

    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi khôi phục {POWERKEEPER_APK_NAME} về system/system_ext: {exc}")
        return False


def _handle_max_fps(work_dir: str, settings) -> None:
    """Stage ``ForceMaxFps.smali`` into the decompiled PowerKeeper source tree.

    Copies the canonical smali patch from ``<project>/bin/maxfps/ForceMaxFps.smali``
    into ``<work_dir>/PowerKeeper_apk_src/smali/classes/com/miui/powerkeeper/utils/ForceMaxFps.smali``,
    creating any missing parent directories. The class is then picked up
    automatically when :func:`recompile_powerkeeper_apk` rebuilds the APK.

    Routed by :data:`_powerkeeper_handlers` after :func:`export_and_decompile_powerkeeper`
    has decompiled PowerKeeper.apk.

    Args:
        work_dir: Working directory containing ``PowerKeeper_apk_src``
        settings: Settings object (unused but required by handler signature)
    """
    FORCE_MAX_FPS_FILENAME = "ForceMaxFps.smali"
    POWERKEEPER_APK_SRC_DIR_NAME = "PowerKeeper_apk_src"

    print("\n[INFO] Đang copy ForceMaxFps.smali vào PowerKeeper_apk_src ...")

    src_path = os.path.join(cwd_path, 'bin', 'maxfps', FORCE_MAX_FPS_FILENAME)
    if not os.path.isfile(src_path):
        print(f"\n[ERROR] Không tìm thấy file nguồn: {src_path}")
        return

    apk_src_dir = os.path.join(work_dir, POWERKEEPER_APK_SRC_DIR_NAME)
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir}. Hãy chạy export + decompile PowerKeeper trước")
        return

    dest_path = os.path.join(
        apk_src_dir,
        "smali",
        "classes",
        "com",
        "miui",
        "powerkeeper",
        "utils",
        FORCE_MAX_FPS_FILENAME,
    )

    try:
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.copy2(src_path, dest_path)
        print(f"\n[OK] Đã copy {FORCE_MAX_FPS_FILENAME} -> {dest_path}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi copy {FORCE_MAX_FPS_FILENAME} vào {dest_path}: {exc}")

    # === Patch DisplayFrameSetting.setScreenEffect(II)V to short-circuit when ForceMaxFps is on ===
    display_setting_file = _find_smali(apk_src_dir, "DisplayFrameSetting.smali")
    if display_setting_file is None:
        print(f"\n[WARN] Không tìm thấy DisplayFrameSetting.smali trong {apk_src_dir} - bỏ qua patch setScreenEffect")
    else:
        _patch_display_frame_setting_set_screen_effect(display_setting_file)

    # === Patch ThermalManager to disable thermal warning dialog while ForceMaxFps is on ===
    thermal_manager_file = _find_smali(apk_src_dir, "ThermalManager.smali")
    if thermal_manager_file is None:
        print(f"\n[WARN] Không tìm thấy ThermalManager.smali trong {apk_src_dir} - bỏ qua patch thermal threshold")
    else:
        _patch_thermal_manager_dialog_threshold(thermal_manager_file)

    # === Patch DisplayDfpsHandler.onForegroundChanged(...)V to early-return while ForceMaxFps is on ===
    #dfps_handler_file = _find_smali(apk_src_dir, "DisplayDfpsHandler.smali")
    #if dfps_handler_file is None:
        #print(f"\n[WARN] Không tìm thấy DisplayDfpsHandler.smali trong {apk_src_dir} - bỏ qua patch onForegroundChanged")
    #else:
        #_patch_display_dfps_foreground_changed(dfps_handler_file)


def _handle_max_fps_systemui(work_dir: str, settings) -> None:
    """Stage SystemUI-namespaced ``ForceMaxFps.smali`` and patch
    ``ThermalController$showThermalToast$1.run()V`` before SystemUI recompiles.

    Routed by :data:`_systemui_handlers` when ``max_fps == '1'``.
    """
    miui_system_ui_src_dir = os.path.join(work_dir, "MiuiSystemUI_apk_src")
    if not os.path.isdir(miui_system_ui_src_dir):
        print(f"\n[WARN] Không tìm thấy thư mục {miui_system_ui_src_dir} - bỏ qua patch MaxFPS SystemUI")
        return

    _stage_systemui_force_max_fps(miui_system_ui_src_dir)

    thermal_toast_file = _find_smali(miui_system_ui_src_dir, "ThermalController$showThermalToast$1.smali")
    if thermal_toast_file is None:
        print(f"\n[WARN] Không tìm thấy ThermalController$showThermalToast$1.smali trong {miui_system_ui_src_dir} - bỏ qua patch toast")
    else:
        _patch_thermal_toast_run(thermal_toast_file)


def _patch_display_frame_setting_set_screen_effect(file_path: str) -> bool:
    """Patch ``setScreenEffect(II)V`` in ``DisplayFrameSetting.smali``.

    Inserts an early-return guard at the top of ``setScreenEffect(II)V``
    (right after ``.locals`` / ``.registers``) whenever
    ``ForceMaxFps.isForceMaxFps(mContext)`` returns true, skipping both the
    ``thermal_limit_refresh_rate`` System property update and
    ``DisplayFeatureManager.setScreenEffect``. Uses only ``v0`` (keeping
    ``p0``/``p1``/``p2`` untouched).

    Idempotent: skips if ``# force_max_fps_patched_v2`` or
    ``ForceMaxFps;->isForceMaxFps`` is already present in the method body.
    """
    import re as _re

    method_pattern = _re.compile(
        r"\.method[^\n()]*\bsetScreenEffect\(II\)V\b",
        _re.MULTILINE,
    )
    end_method_pattern = _re.compile(r"^\s*\.end\s+method", _re.MULTILINE)
    locals_pattern = _re.compile(r"^([ \t]*)\.(locals|registers)[ \t]+(\d+)", _re.MULTILINE)

    patch_marker = "force_max_fps_patched_v2"
    insert_block = (
        "\n"
        f"    # {patch_marker}\n"
        "    iget-object v0, p0, Lcom/miui/powerkeeper/statemachine/DisplayFrameSetting;->mContext:Landroid/content/Context;\n"
        "\n"
        "    invoke-static {v0}, Lcom/miui/powerkeeper/utils/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z\n"
        "\n"
        "    move-result v0\n"
        "\n"
        "    if-eqz v0, :cond_fmf_orig\n"
        "\n"
        "    return-void\n"
        "\n"
        "    :cond_fmf_orig\n"
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    method_match = method_pattern.search(content)
    if method_match is None:
        print(f"\n[WARN] Không tìm thấy method setScreenEffect(II)V trong {os.path.basename(file_path)}")
        return False

    method_start = method_match.end()
    end_match = end_method_pattern.search(content, method_start)
    if end_match is None:
        print(f"\n[WARN] Không tìm thấy .end method sau setScreenEffect(II)V trong {os.path.basename(file_path)}")
        return False

    method_end = end_match.start()
    method_body = content[method_start:method_end]

    if patch_marker in method_body or "ForceMaxFps;->isForceMaxFps" in method_body:
        print(f"\n[OK] Bỏ qua {os.path.basename(file_path)}: setScreenEffect(II)V đã được patch trước đó")
        return True

    dir_match = locals_pattern.search(method_body)
    if dir_match is None:
        print(f"\n[WARN] Không tìm thấy .locals/.registers trong setScreenEffect(II)V của {os.path.basename(file_path)}")
        return False

    indent, kind, count = dir_match.group(1), dir_match.group(2), int(dir_match.group(3))
    min_count = 1 if kind == "locals" else 4
    new_dir = f"{indent}.{kind} {max(count, min_count)}"
    final_body = (
        method_body[:dir_match.start()]
        + new_dir
        + "\n"
        + insert_block
        + method_body[dir_match.end():]
    )

    new_content = content[:method_start] + final_body + content[method_end:]

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(f"\n[OK] Đã patch setScreenEffect(II)V trong {os.path.basename(file_path)}")
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False


def _patch_thermal_manager_dialog_threshold(file_path: str) -> bool:
    """Patch thermal-warning dialog thresholds in ``ThermalManager.getThermalParams()V``.

    Bumps ``.locals`` to at least ``6`` (or ``.registers`` to ``7``) so scratch
    register ``v5`` never clobbers ``v2`` or ``v3`` (which hold the default
    threshold arguments for ``SimpleSettings$Misc.getInt``). Forces ``v0`` to
    ``0x7fffffff`` before each threshold ``iput`` when ``ForceMaxFps`` is on.
    """
    import re as _re

    patches = [
        {
            "marker": "force_max_fps_thermal_patched_v2",
            "ok_label": "mAllowedShowDialogBatteryTempThreshhold",
            "skip_label": "thermal threshold đã được patch trước đó",
            "target_iput": (
                "iput v0, p0, "
                "Lcom/miui/powerkeeper/feedbackcontrol/ThermalManager;"
                "->mAllowedShowDialogBatteryTempThreshhold:I"
            ),
            "insert_block": (
                "    iget-object v5, p0, "
                "Lcom/miui/powerkeeper/feedbackcontrol/ThermalManager;"
                "->mContext:Landroid/content/Context;\n"
                "\n"
                "    invoke-static {v5}, Lcom/miui/powerkeeper/utils/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z\n"
                "\n"
                "    move-result v5\n"
                "\n"
                "    if-eqz v5, :cond_dlg_norm\n"
                "\n"
                "    const v0, 0x7fffffff\n"
                "\n"
                "    :cond_dlg_norm\n"
            ),
        },
        {
            "marker": "force_max_fps_bench_thermal_patched_v2",
            "ok_label": "mAllowedShowBenchmarkDialogBatteryTempThreshhold",
            "skip_label": "benchmark thermal threshold đã được patch trước đó",
            "target_iput": (
                "iput v0, p0, "
                "Lcom/miui/powerkeeper/feedbackcontrol/ThermalManager;"
                "->mAllowedShowBenchmarkDialogBatteryTempThreshhold:I"
            ),
            "insert_block": (
                "    iget-object v5, p0, "
                "Lcom/miui/powerkeeper/feedbackcontrol/ThermalManager;"
                "->mContext:Landroid/content/Context;\n"
                "\n"
                "    invoke-static {v5}, Lcom/miui/powerkeeper/utils/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z\n"
                "\n"
                "    move-result v5\n"
                "\n"
                "    if-eqz v5, :cond_bench_norm\n"
                "\n"
                "    const v0, 0x7fffffff\n"
                "\n"
                "    :cond_bench_norm\n"
            ),
        },
    ]

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    method_match = _re.search(r"\.method[^\n]*\bgetThermalParams\(\)V", content)
    if method_match is None:
        print(f"\n[WARN] Không tìm thấy getThermalParams()V trong {os.path.basename(file_path)}")
        return False

    method_start = method_match.end()
    end_match = _re.search(r"^\s*\.end\s+method", content[method_start:], _re.MULTILINE)
    if end_match is None:
        print(f"\n[WARN] Không tìm thấy .end method sau getThermalParams()V trong {os.path.basename(file_path)}")
        return False

    method_end = method_start + end_match.start()
    body = content[method_start:method_end]
    original_body = body

    need_bump = False
    for patch in patches:
        if patch["marker"] in body:
            print(f"\n[OK] Bỏ qua {os.path.basename(file_path)}: {patch['skip_label']}")
            continue

        target_idx = body.find(patch["target_iput"])
        if target_idx == -1:
            field_name = patch["target_iput"].rsplit("->", 1)[-1]
            print(f"\n[WARN] Không tìm thấy dòng iput {field_name} trong {os.path.basename(file_path)}")
            continue

        line_start = body.rfind("\n", 0, target_idx) + 1
        body = (
            body[:line_start]
            + patch["insert_block"]
            + f"    # {patch['marker']}\n"
            + body[line_start:]
        )
        need_bump = True
        print(f"\n[OK] Đã patch {patch['ok_label']} trong {os.path.basename(file_path)}")

    if not need_bump or body == original_body:
        return True

    def _bump(m):
        indent, kind, cnt = m.group(1), m.group(2), int(m.group(3))
        min_cnt = 6 if kind == "locals" else 7
        return f"{indent}.{kind} {max(cnt, min_cnt)}"

    body, bumped = _re.subn(r"^([ \t]*)\.(locals|registers)[ \t]+(\d+)", _bump, body, count=1, flags=_re.MULTILINE)
    if bumped == 0:
        print(f"\n[WARN] Không tìm thấy .locals/.registers trong getThermalParams()V của {os.path.basename(file_path)}")
        return False

    new_content = content[:method_start] + body + content[method_end:]
    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False


def _patch_thermal_toast_run(file_path: str) -> bool:
    """Patch ``run()V`` in ``ThermalController$showThermalToast$1.smali``.

    Injects an early-return guard immediately after ``.locals`` / ``.registers``
    (at the top of ``run()V``, before the toast is created/shown) checking
    ``Lcom/android/systemui/util/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z``.
    Uses only ``v0`` within ``.locals >= 2``.

    Idempotent: skips if ``# force_max_fps_toast_patched_v2`` or
    ``ForceMaxFps;->isForceMaxFps`` is already in the method body.
    """
    import re as _re

    patch_marker = "force_max_fps_toast_patched_v2"
    method_pattern = _re.compile(r"\.method[^\n()]*\brun\(\)V\b", _re.MULTILINE)
    end_method_pattern = _re.compile(r"^\s*\.end\s+method", _re.MULTILINE)
    locals_pattern = _re.compile(r"^([ \t]*)\.(locals|registers)[ \t]+(\d+)", _re.MULTILINE)

    inject_block = (
        "\n"
        f"    # {patch_marker}\n"
        "    iget-object v0, p0, Lcom/android/systemui/controlcenter/policy/ThermalController$showThermalToast$1;->this$0:Lcom/android/systemui/controlcenter/policy/ThermalController;\n"
        "\n"
        "    if-eqz v0, :cond_run_norm\n"
        "\n"
        "    iget-object v0, v0, Lcom/android/systemui/controlcenter/policy/ThermalController;->context:Landroid/content/Context;\n"
        "\n"
        "    invoke-static {v0}, Lcom/android/systemui/util/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z\n"
        "\n"
        "    move-result v0\n"
        "\n"
        "    if-eqz v0, :cond_run_norm\n"
        "\n"
        "    return-void\n"
        "\n"
        "    :cond_run_norm\n"
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    method_match = method_pattern.search(content)
    if method_match is None:
        print(f"\n[WARN] Không tìm thấy method run()V trong {os.path.basename(file_path)}")
        return False

    method_start = method_match.end()
    end_match = end_method_pattern.search(content, method_start)
    if end_match is None:
        print(f"\n[WARN] Không tìm thấy .end method sau run()V trong {os.path.basename(file_path)}")
        return False

    method_end = end_match.start()
    method_body = content[method_start:method_end]

    if patch_marker in method_body or "ForceMaxFps;->isForceMaxFps" in method_body:
        print(f"\n[OK] Bỏ qua {os.path.basename(file_path)}: run()V đã được patch trước đó")
        return True

    dir_match = locals_pattern.search(method_body)
    if dir_match is None:
        print(f"\n[WARN] Không tìm thấy .locals/.registers trong run()V của {os.path.basename(file_path)}")
        return False

    indent, kind, count = dir_match.group(1), dir_match.group(2), int(dir_match.group(3))
    min_count = 2 if kind == "locals" else 3
    new_dir = f"{indent}.{kind} {max(count, min_count)}"
    final_body = (
        method_body[:dir_match.start()]
        + new_dir
        + "\n"
        + inject_block
        + method_body[dir_match.end():]
    )

    new_content = content[:method_start] + final_body + content[method_end:]

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(f"\n[OK] Đã patch run()V trong {os.path.basename(file_path)}")
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False


def _patch_display_dfps_foreground_changed(file_path: str) -> bool:
    """Patch ``onForegroundChanged(Lmiui/process/ForegroundInfo;)V`` in ``DisplayDfpsHandler.smali``.

    Right after the method's ``.locals`` / ``.registers`` directive, inject a
    ForceMaxFps guard that returns early if max-FPS is active (using ``v0`` and
    ensuring ``.locals >= 1`` / ``.registers >= 3``). The original method body
    continues unchanged at label ``:ur_force_max_continue``.
    """
    import re as _re

    patch_marker = "force_max_fps_dfps_foreground_patched_v1"
    method_pattern = _re.compile(
        r"\.method[^\n]*\bonForegroundChanged\(Lmiui/process/ForegroundInfo;\)V\b",
        _re.MULTILINE,
    )
    end_method_pattern = _re.compile(r"^\s*\.end\s+method", _re.MULTILINE)
    locals_pattern = _re.compile(r"^([ \t]*)\.(locals|registers)[ \t]+(\d+)", _re.MULTILINE)

    inject_bundle = (
        "\n"
        f"    # {patch_marker}\n"
        "\n"
        "    iget-object v0, p0, Lcom/miui/powerkeeper/statemachine/DisplayDfpsHandler;->mContext:Landroid/content/Context;\n"
        "\n"
        "    invoke-static {v0}, Lcom/miui/powerkeeper/utils/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z\n"
        "\n"
        "    move-result v0\n"
        "\n"
        "    if-eqz v0, :ur_force_max_continue\n"
        "\n"
        "    return-void\n"
        "\n"
        "    :ur_force_max_continue\n"
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    method_match = method_pattern.search(content)
    if method_match is None:
        print(
            f"\n[WARN] Không tìm thấy method onForegroundChanged(Lmiui/process/ForegroundInfo;)V "
            f"trong {os.path.basename(file_path)}"
        )
        return False

    method_start = method_match.end()
    end_match = end_method_pattern.search(content, method_start)
    if end_match is None:
        print(
            f"\n[WARN] Không tìm thấy .end method sau onForegroundChanged trong "
            f"{os.path.basename(file_path)}"
        )
        return False

    method_end = end_match.start()
    method_body = content[method_start:method_end]

    if patch_marker in method_body or "ForceMaxFps;->isForceMaxFps" in method_body:
        print(
            f"\n[OK] Bỏ qua {os.path.basename(file_path)}: onForegroundChanged đã được patch trước đó"
        )
        return True

    dir_match = locals_pattern.search(method_body)
    if dir_match is None:
        print(
            f"\n[WARN] Không tìm thấy dòng .locals/.registers trong onForegroundChanged của "
            f"{os.path.basename(file_path)}"
        )
        return False

    indent, kind, count = dir_match.group(1), dir_match.group(2), int(dir_match.group(3))
    min_count = 1 if kind == "locals" else 3
    new_dir = f"{indent}.{kind} {max(count, min_count)}"
    new_body = (
        method_body[:dir_match.start()]
        + new_dir
        + inject_bundle
        + method_body[dir_match.end():]
    )

    new_content = content[:method_start] + new_body + content[method_end:]

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(new_content)
        print(
            f"\n[OK] Đã patch onForegroundChanged trong {os.path.basename(file_path)}"
        )
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False


def recompile_provision_apk(work_dir: str, project_dir: str = None) -> bool:
    """Rebuild Provision.apk from decompiled source directory.
    
    This function recompiles the Provision.apk from the Provision_apk_src directory
    using APKEditor.jar, then removes the source directory after successful build.
    
    Args:
        work_dir: Working directory containing Provision_apk_src and APKEditor.jar
        project_dir: Project directory to read SDK version (defaults to work_dir)
        
    Returns:
        True if recompilation successful, False otherwise
    """
    import subprocess
    import shutil
    
    PROVISION_APK_NAME = "Provision.apk"
    PROVISION_APK_SRC_DIR_NAME = "Provision_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir or work_dir)
    
    print("\n[INFO] Đang recompile Provision.apk...")
    
    apk_src_dir = os.path.join(work_dir, PROVISION_APK_SRC_DIR_NAME)
    output_apk = os.path.join(work_dir, PROVISION_APK_NAME)
    
    # Find APKEditor.jar - check work_dir first, then cwd_path
    apk_editor_jar = os.path.join(work_dir, APK_EDITOR_JAR_NAME)
    if not os.path.isfile(apk_editor_jar):
        apk_editor_jar = os.path.join(cwd_path, 'bin', 'apktool', APK_EDITOR_JAR_NAME)
    
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir} để build lại APK")
        return False
    
    if not os.path.isfile(apk_editor_jar):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_jar}")
        return False
    
    try:
        if os.path.exists(output_apk):
            os.remove(output_apk)
        
        cmd = [
            "java",
            "-jar",
            apk_editor_jar,
            "b",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            apk_src_dir,
            "-o",
            output_apk,
        ]
        
        print(f"\n[INFO] Đang build lại {PROVISION_APK_NAME} từ {PROVISION_APK_SRC_DIR_NAME}...")
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            cwd=work_dir
        )
        
        if not os.path.isfile(output_apk):
            print(f"\n[ERROR] Build lại thất bại: không tạo được file output")
            return False
        
        print(f"\n[OK] Build lại thành công -> {output_apk}")
        
        # Remove source directory after successful build
        try:
            shutil.rmtree(apk_src_dir, ignore_errors=True)
            print(f"\n[OK] Đã xóa thư mục source tạm: {apk_src_dir}")
        except Exception:
            print(f"\n[WARN] Không xóa được thư mục source tạm: {apk_src_dir}")
        
        return True
    
    except subprocess.CalledProcessError as exc:
        err = (exc.stderr or exc.stdout or "").strip()
        if err:
            print(f"\n[ERROR] Lỗi khi build lại {PROVISION_APK_NAME}: {err}")
        else:
            print(f"\n[ERROR] Lỗi khi build lại {PROVISION_APK_NAME} (exit code {exc.returncode})")
        return False
    
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi build lại {PROVISION_APK_NAME}: {exc}")
        return False


def restore_recompiled_provision_to_project(project_dir: str, work_dir: str) -> bool:
    """Move the newly built Provision.apk back into system_ext partition.
    
    This function takes the recompiled Provision.apk from work_dir and moves it
    back to the original location in the system_ext partition.
    
    Args:
        project_dir: Project directory containing partition folders (system_ext, etc.)
        work_dir: Working directory where the rebuilt Provision.apk is located
        
    Returns:
        True if restore successful, False otherwise
    """
    import shutil
    import glob
    
    PROVISION_APK_NAME = "Provision.apk"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    
    rebuilt_apk = os.path.join(work_dir, PROVISION_APK_NAME)
    apk_editor_in_workdir = os.path.join(work_dir, APK_EDITOR_JAR_NAME)
    
    if not os.path.isfile(rebuilt_apk):
        print(f"\n[ERROR] Không tìm thấy APK đã build lại tại {rebuilt_apk}")
        return False
    
    # Find system_ext partition root
    # Try nested first: project_dir/system_ext/system_ext
    # Then direct: project_dir/system_ext
    system_ext_nested = os.path.join(project_dir, "system_ext", "system_ext")
    system_ext_direct = os.path.join(project_dir, "system_ext")
    
    if os.path.isdir(system_ext_nested):
        system_ext_root = system_ext_nested
    elif os.path.isdir(system_ext_direct):
        system_ext_root = system_ext_direct
    else:
        print("\n[ERROR] Không tìm thấy partition system_ext để khôi phục Provision.apk")
        return False
    
    # Find Provision.apk in system_ext
    pattern = os.path.join(system_ext_root, "**", PROVISION_APK_NAME)
    apk_candidates = sorted(glob.glob(pattern, recursive=True))
    
    if not apk_candidates:
        print("\n[ERROR] Không tìm thấy đích Provision.apk trong system_ext để ghi đè")
        return False
    
    target_apk = apk_candidates[0]
    
    try:
        # Remove old apk if exists
        if os.path.exists(target_apk):
            try:
                os.remove(target_apk)
            except Exception:
                pass
        
        # Move rebuilt apk to target location
        shutil.move(rebuilt_apk, target_apk)
        print(f"\n[OK] Đã di chuyển {PROVISION_APK_NAME} mới build -> {target_apk}")
        
        # Clean up APKEditor.jar if exists in work_dir
        if os.path.exists(apk_editor_in_workdir):
            try:
                os.remove(apk_editor_in_workdir)
                print(f"\n[OK] Đã xóa file tạm: {apk_editor_in_workdir}")
            except Exception:
                print(f"\n[WARN] Không xóa được file tạm: {apk_editor_in_workdir}")
        
        return True
        
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi khôi phục {PROVISION_APK_NAME} về system_ext: {exc}")
        return False


def recompile_setting_apk(work_dir: str, project_dir: str = None) -> bool:
    """Rebuild Settings.apk from decompiled source directory.
    
    This function recompiles the Settings.apk from the Settings_apk_src directory
    using APKEditor.jar, then removes the source directory after successful build.
    
    Args:
        work_dir: Working directory containing Settings_apk_src and APKEditor.jar
        project_dir: Project directory to read SDK version (defaults to work_dir)
        
    Returns:
        True if recompilation successful, False otherwise
    """
    import subprocess
    import shutil
    
    SETTINGS_APK_NAME = "Settings.apk"
    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir or work_dir)
    
    print("\n[INFO] Đang recompile Settings.apk...")
    
    apk_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    output_apk = os.path.join(work_dir, SETTINGS_APK_NAME)
    
    # Find APKEditor.jar - check work_dir first, then cwd_path
    apk_editor_jar = os.path.join(work_dir, APK_EDITOR_JAR_NAME)
    if not os.path.isfile(apk_editor_jar):
        apk_editor_jar = os.path.join(cwd_path, APK_EDITOR_JAR_NAME)
    
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir} để build lại APK")
        return False
    
    if not os.path.isfile(apk_editor_jar):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_jar}")
        return False
    
    try:
        # Remove old output if exists
        if os.path.exists(output_apk):
            try:
                os.remove(output_apk)
            except Exception:
                pass
        
        cmd = [
            "java",
            "-jar",
            apk_editor_jar,
            "b",
            "-framework-version",
            str(APK_EDITOR_FRAMEWORK_VERSION),
            "-i",
            apk_src_dir,
            "-o",
            output_apk,
        ]
        
        print(f"\n[INFO] Đang build lại {SETTINGS_APK_NAME} từ {SETTINGS_APK_SRC_DIR_NAME}...")
        result = subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            cwd=work_dir
        )
        
        if not os.path.isfile(output_apk):
            print(f"\n[ERROR] Build lại thất bại: không tạo được file output")
            return False
        
        print(f"\n[OK] Build lại thành công -> {output_apk}")
        
        # Remove source directory after successful build
        try:
            shutil.rmtree(apk_src_dir, ignore_errors=True)
            print(f"\n[OK] Đã xóa thư mục source tạm: {apk_src_dir}")
        except Exception:
            print(f"\n[WARN] Không xóa được thư mục source tạm: {apk_src_dir}")
        
        return True
    
    except subprocess.CalledProcessError as exc:
        err = (exc.stderr or exc.stdout or "").strip()
        if err:
            print(f"\n[ERROR] Lỗi khi build lại {SETTINGS_APK_NAME}: {err}")
        else:
            print(f"\n[ERROR] Lỗi khi build lại {SETTINGS_APK_NAME} (exit code {exc.returncode})")
        return False
    
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi build lại {SETTINGS_APK_NAME}: {exc}")
        return False

def restore_recompiled_settings_to_project(project_dir: str, work_dir: str) -> bool:
    """Move the newly built Settings.apk back into system_ext partition.
    
    This function takes the recompiled Settings.apk from work_dir and moves it
    back to the original location in the system_ext partition.
    
    Args:
        project_dir: Project directory containing partition folders (system_ext, etc.)
        work_dir: Working directory where the rebuilt Settings.apk is located
        
    Returns:
        True if restore successful, False otherwise
    """
    import shutil
    import glob
    
    SETTINGS_APK_NAME = "Settings.apk"
    
    rebuilt_apk = os.path.join(work_dir, SETTINGS_APK_NAME)
    if not os.path.isfile(rebuilt_apk):
        print(f"\n[ERROR] Không tìm thấy APK đã build lại tại {rebuilt_apk}")
        return False
    
    # Find system_ext partition root
    # Try nested first: project_dir/system_ext/system_ext
    # Then direct: project_dir/system_ext
    system_ext_nested = os.path.join(project_dir, "system_ext", "system_ext")
    system_ext_direct = os.path.join(project_dir, "system_ext")
    
    if os.path.isdir(system_ext_nested):
        system_ext_root = system_ext_nested
    elif os.path.isdir(system_ext_direct):
        system_ext_root = system_ext_direct
    else:
        print("\n[ERROR] Không tìm thấy partition system_ext để khôi phục Settings.apk")
        return False
    
    # Find Settings.apk in system_ext
    pattern = os.path.join(system_ext_root, "**", SETTINGS_APK_NAME)
    apk_candidates = sorted(glob.glob(pattern, recursive=True))
    
    if not apk_candidates:
        print("\n[ERROR] Không tìm thấy đích Settings.apk trong system_ext để ghi đè")
        return False
    
    target_apk = apk_candidates[0]
    
    try:
        # Remove old apk if exists
        if os.path.exists(target_apk):
            try:
                os.remove(target_apk)
            except Exception:
                pass
        
        # Move rebuilt apk to target location
        shutil.move(rebuilt_apk, target_apk)
        print(f"\n[OK] Đã di chuyển {SETTINGS_APK_NAME} mới build -> {target_apk}")
        return True
    
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi khôi phục {SETTINGS_APK_NAME} về system_ext: {exc}")
        return False



def _handle_thermal_manager(work_dir: str, settings) -> None:
    """Stage ``ThermalHook*.smali`` from ``bin/themal/thermalzk`` into PowerKeeper.

    Copies the entire ``thermalzk`` directory — ``ThermalHook.smali`` plus its
    inner-class variants (``ThermalHook$1.smali`` ... ``ThermalHook$5$1.smali``)
    — from ``<project>/bin/themal/thermalzk/`` into
    ``<work_dir>/PowerKeeper_apk_src/smali/classes/com/thermalzk/`` so the
    classes land under package ``Lcom/thermalzk/`` (matching the ``.class``
    declaration in each smali file). The classes are picked up automatically
    when :func:`recompile_powerkeeper_apk` rebuilds the APK.

    Routed by :data:`_powerkeeper_handlers` when the ``thermal_manager``
    setting is enabled, after :func:`export_and_decompile_powerkeeper` has
    decompiled PowerKeeper.apk.

    Args:
        work_dir: Working directory containing ``PowerKeeper_apk_src``.
        settings: Settings object (unused but required by handler signature).
    """
    THERMAL_PKG_NAME = "thermalzk"
    POWERKEEPER_APK_SRC_DIR_NAME = "PowerKeeper_apk_src"

    print("\n[INFO] Đang copy thư mục thermalzk vào PowerKeeper_apk_src ...")

    src_dir = os.path.join(cwd_path, "bin", "themal", THERMAL_PKG_NAME)
    if not os.path.isdir(src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục nguồn: {src_dir}")
        return

    apk_src_dir = os.path.join(work_dir, POWERKEEPER_APK_SRC_DIR_NAME)
    if os.path.isdir(apk_src_dir) is False:
        print(
            f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir}. "
            f"Hãy chạy export + decompile PowerKeeper trước"
        )
        return

    dest_dir = os.path.join(
        apk_src_dir,
        "smali",
        "classes",
        "com",
        THERMAL_PKG_NAME,
    )

    src_files = [
        f for f in os.listdir(src_dir)
        if os.path.isfile(os.path.join(src_dir, f))
    ]
    if not src_files:
        print(f"\n[WARN] Thư mục nguồn {src_dir} rỗng - không có file nào để copy")
        return

    try:
        os.makedirs(dest_dir, exist_ok=True)
        shutil.copytree(src_dir, dest_dir, dirs_exist_ok=True)
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi copy {src_dir} -> {dest_dir}: {exc}")
        return

    print(
        f"\n[OK] Đã copy {len(src_files)} file(s) từ {src_dir} -> {dest_dir}"
    )

    # === Add public zkContext field to PowerKeeperApplication for ThermalHook to access ===
    powerkeeper_app_file = _find_smali(apk_src_dir, "PowerKeeperApplication.smali")
    if powerkeeper_app_file is None:
        print(
            f"\n[WARN] Không tìm thấy PowerKeeperApplication.smali trong {apk_src_dir} - bỏ qua patch zkContext"
        )
    else:
        _patch_powerkeeper_application_zk_context(powerkeeper_app_file)
        _patch_powerkeeper_application_oncreate(powerkeeper_app_file)


def _patch_powerkeeper_application_zk_context(file_path: str) -> bool:
    """Add ``zkContext`` static field to ``PowerKeeperApplication.smali``.

    Locates the line
    ``.field private static c:Landroid/content/Context;``
    and inserts ``.field public static zkContext:Landroid/content/Context;``
    directly underneath it. The new public field gives the ``ThermalHook``
    classes staged by :func:`_handle_thermal_manager` a static handle to
    the application ``Context``.

    Idempotent: if the ``zkContext`` field is already present the call is
    a no-op and reports ``[OK] Bỏ qua ... đã patch zkContext trước đó``.
    """
    import re as _re

    target_field = ".field private static c:Landroid/content/Context;"
    new_field = ".field public static zkContext:Landroid/content/Context;"
    marker_field = "zkContext:Landroid/content/Context;"

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    if marker_field in content:
        print(
            f"\n[OK] Bỏ qua {os.path.basename(file_path)}: đã patch zkContext trước đó"
        )
        return True

    if target_field not in content:
        print(
            f"\n[WARN] Không tìm thấy '{target_field}' trong "
            f"{os.path.basename(file_path)} - bỏ qua patch zkContext"
        )
        return False

    new_content = content.replace(
        target_field,
        f"{target_field}\n{new_field}",
        1,
    )

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore", newline="\n") as fh:
            fh.write(new_content)
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False

    print(
        f"\n[OK] Đã thêm '{new_field}' dưới '{target_field}' trong "
        f"{os.path.basename(file_path)}"
    )
    return True


def _patch_powerkeeper_application_oncreate(file_path: str) -> bool:
    """Inject ThermalHook bootstrap calls into ``PowerKeeperApplication.onCreate()V``.

    Two edits are applied inside the ``onCreate()V`` method body:

    1. Below the line
       ``invoke-super {p0}, Landroid/app/Application;->onCreate()V``
       insert
       ``sput-object p0, Lcom/miui/powerkeeper/PowerKeeperApplication;->zkContext:Landroid/content/Context;``
       so the static ``zkContext`` field declared by
       :func:`_patch_powerkeeper_application_zk_context` is initialised as
       soon as the application starts.

    2. Above the last ``return-void`` statement, insert the ThermalHook
       bootstrap block that reads the cached context and triggers
       ``ThermalHook.init()``.

    Idempotent: if the ThermalHook bootstrap marker
    ``Lcom/thermalzk/ThermalHook;->init()V`` is already present the call is
    a no-op and reports
    ``[OK] Bỏ qua ... đã patch onCreate()V trước đó``.
    """
    import re as _re

    marker_invoke = "Lcom/thermalzk/ThermalHook;->init()V"
    sput_line = (
        "    sput-object p0, "
        "Lcom/miui/powerkeeper/PowerKeeperApplication;"
        "->zkContext:Landroid/content/Context;"
    )
    init_block = (
        "    sget-object v0, "
        "Lcom/miui/powerkeeper/PowerKeeperApplication;"
        "->zkContext:Landroid/content/Context;\n"
        "    invoke-static {v0}, "
        "Lcom/thermalzk/ThermalHook;->getInstance("
        "Landroid/content/Context;"
        ")Lcom/thermalzk/ThermalHook;\n"
        "    move-result-object v0\n"
        "    invoke-virtual {v0}, "
        "Lcom/thermalzk/ThermalHook;->init()V"
    )
    super_invoke = (
        "invoke-super {p0}, "
        "Landroid/app/Application;->onCreate()V"
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    if marker_invoke in content:
        print(
            f"\n[OK] Bỏ qua {os.path.basename(file_path)}: "
            "đã patch onCreate()V trước đó"
        )
        return True

    method_pattern = _re.compile(
        r"\.method[^\n]*\bonCreate\(\)V\b.*?(?=^\.end method)",
        _re.MULTILINE | _re.DOTALL,
    )
    method_match = method_pattern.search(content)
    if method_match is None:
        print(
            f"\n[WARN] Không tìm thấy method onCreate()V trong "
            f"{os.path.basename(file_path)} - bỏ qua patch onCreate()V"
        )
        return False

    method_start = method_match.start()
    method_end = method_match.end()
    method_body = content[method_start:method_end]

    # --- Step 1: inject sput-object right below the invoke-super call ---
    super_pattern = _re.compile(
        r"^[ \t]*" + _re.escape(super_invoke) + r"[ \t]*$",
        _re.MULTILINE,
    )
    super_match = super_pattern.search(method_body)
    if super_match is None:
        print(
            f"\n[WARN] Không tìm thấy dòng '{super_invoke}' trong onCreate()V của "
            f"{os.path.basename(file_path)} - bỏ qua patch onCreate()V"
        )
        return False

    method_body = (
        method_body[: super_match.end()]
        + "\n"
        + sput_line
        + method_body[super_match.end():]
    )

    # --- Step 2: bump .locals N -> N+1 to make room for v0 ---
    locals_pattern = _re.compile(
        r"^([ \t]*)\.locals[ \t]+(\d+)\b",
        _re.MULTILINE,
    )
    locals_match = locals_pattern.search(method_body)
    if locals_match is not None:
        current = int(locals_match.group(2))
        new_locals = max(1, current + 1)
        method_body = locals_pattern.sub(
            lambda m: f"{m.group(1)}.locals {new_locals}",
            method_body,
            count=1,
        )

    # --- Step 3: inject init block above the last return-void ---
    last_return_idx = method_body.rfind("return-void")
    if last_return_idx == -1:
        print(
            f"\n[WARN] Không tìm thấy 'return-void' trong onCreate()V của "
            f"{os.path.basename(file_path)} - bỏ qua patch onCreate()V"
        )
        return False

    line_start = method_body.rfind("\n", 0, last_return_idx) + 1
    method_body = (
        method_body[:line_start]
        + init_block
        + "\n"
        + method_body[line_start:]
    )

    new_content = content[:method_start] + method_body + content[method_end:]

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore", newline="\n") as fh:
            fh.write(new_content)
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False

    print(
        f"\n[OK] Đã patch onCreate()V của {os.path.basename(file_path)} - "
        "inject sput-object + ThermalHook.init()"
    )
    return True


def _handle_google_services_default(work_dir: str, settings) -> None:
    """Patch Provision.apk Utils.smali to enable Google Services by default.
    
    This handler modifies the setGmsAppEnabledStateForCn method in Utils.smali
    to change if-eq/if-eqz to if-ne, allowing Google Services to be enabled 
    by default in China region.
    
    The process:
    1. Export and decompile Provision.apk from system_ext
    2. Find Utils.smali in Provision_apk_src
    3. Locate method containing setGmsAppEnabledStateForCn
    4. Find invoke getApplicationEnabledSetting call
    5. Change if-eq/if-eqz after move-result to if-ne
    6. Recompile Provision.apk
    7. Restore to system_ext
    
    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    import re
    
    PROVISION_APK_SRC_DIR_NAME = "Provision_apk_src"
    
    print("\n[INFO] Đang patch Provision.apk để bật Google Services mặc định...")
    
    # Get project_dir from work_dir
    project_dir = work_dir
    
    # Step 2: Find Utils.smali file
    apk_src_dir = os.path.join(work_dir, PROVISION_APK_SRC_DIR_NAME)
    utils_file = os.path.join(
        apk_src_dir,
        "smali",
        "classes",
        "com",
        "android",
        "provision",
        "Utils.smali"
    )
    
    invoke_pattern = re.compile(
        r"invoke-virtual \{v0, v\d+\}, "
        r"Landroid/content/pm/PackageManager;->getApplicationEnabledSetting\(Ljava/lang/String;\)I"
    )
    
    if not os.path.isfile(utils_file):
        print(f"\n[ERROR] Không tìm thấy file cần patch: {utils_file}")
        return
    
    try:
        with open(utils_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        method_start = -1
        method_end = -1
        patched = False
        
        for idx, line in enumerate(lines):
            if line.startswith(".method "):
                method_start = idx
                method_end = -1
                continue
            
            if method_start != -1 and ".end method" in line:
                method_end = idx
                block_text = "".join(lines[method_start:method_end + 1])
                if "setGmsAppEnabledStateForCn" not in block_text:
                    method_start = -1
                    continue
                
                # Found the target method
                for block_idx in range(method_start, method_end):
                    if not invoke_pattern.search(lines[block_idx]):
                        continue
                    
                    # Find move-result after invoke
                    move_result_idx = -1
                    for scan_idx in range(block_idx + 1, method_end):
                        if "move-result" in lines[scan_idx]:
                            move_result_idx = scan_idx
                            break
                    
                    if move_result_idx == -1:
                        print("\n[WARN] Không tìm thấy move-result sau getApplicationEnabledSetting trong Utils.smali")
                        return
                    
                    # Find and patch if-eq/if-eqz after move-result
                    for scan_idx in range(move_result_idx + 1, method_end):
                        if "if-ne" in lines[scan_idx]:
                            print("\n[OK] Bỏ qua patch Provision Utils: nội dung đã tồn tại.")
                            patched = True
                            break
                        if "if-eq" not in lines[scan_idx]:
                            continue
                        
                        # Patch: replace if-eq or if-eqz with if-ne
                        lines[scan_idx] = re.sub(r"\bif-eqz?\b", "if-ne", lines[scan_idx], count=1)
                        with open(utils_file, 'w', encoding='utf-8', errors='ignore') as f:
                            f.writelines(lines)
                        print("\n[OK] Đã patch Utils.smali cho setGmsAppEnabledStateForCn")
                        patched = True
                        break
                    
                    if patched:
                        break
                    
                    print("\n[WARN] Không tìm thấy dòng if-eq/if-eqz sau move-result trong Utils.smali")
                    return
                
                if not patched:
                    print("\n[WARN] Không tìm thấy lời gọi getApplicationEnabledSetting trong method mục tiêu của Utils.smali")
                    return
                break
        
        if method_start == -1:
            print("\n[WARN] Không tìm thấy method chứa setGmsAppEnabledStateForCn trong Utils.smali")
            return
            
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi patch Utils.smali: {exc}")


def _handle_replace_logo_hyperur(work_dir: str, settings) -> None:
    """Replace logo files from bin/logo into Settings_apk_src.
    
    This handler copies logo files from bin/logo directory structure into
    the Settings APK source:
        - drawable/        -> <settings_src>/resources/package_1/res/drawable/
        - drawable-night/  -> <settings_src>/resources/package_1/res/drawable-night/
        - layout/          -> <settings_src>/resources/package_1/res/layout/
    
    Each file in bin/logo is copied to overwrite the matching file name
    in the corresponding target directory within Settings source.
    
    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    
    print("\n[INFO] Đang thay thế logo cho Settings...")
    
    logo_dir = os.path.join(cwd_path, 'bin', 'logo')
    if not os.path.isdir(logo_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục logo tại {logo_dir}")
        return
    
    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    if not os.path.isdir(settings_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return
    
    settings_res_dir = os.path.join(settings_src_dir, "resources", "package_1", "res")
    if not os.path.isdir(settings_res_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục {settings_res_dir}")
        return
    
    replaced_count = 0
    missing_count = 0
    skipped_count = 0
    
    # Walk through all files in logo directory
    for root, dirs, files in os.walk(logo_dir):
        for filename in files:
            logo_file = os.path.join(root, filename)
            
            try:
                # Get relative path from logo_dir
                rel_path = os.path.relpath(logo_file, logo_dir)
                rel_dir = os.path.dirname(rel_path)
                
                # Construct target path
                target_dir = os.path.join(settings_res_dir, rel_dir)
                target_file = os.path.join(target_dir, filename)
                
                if not os.path.isdir(target_dir):
                    print(f"\n[WARN] Bỏ qua, không tồn tại thư mục đích {target_dir}")
                    skipped_count += 1
                    continue
                
                if not os.path.isfile(target_file):
                    print(f"\n[WARN] Bỏ qua, không tìm thấy file trùng tên '{filename}' trong {target_dir}")
                    missing_count += 1
                    continue
                
                try:
                    shutil.copy2(logo_file, target_file)
                    replaced_count += 1
                    print(f"\n[OK] Đã thay thế {rel_path} -> {target_file}")
                except Exception as exc:
                    print(f"\n[ERROR] Lỗi khi thay thế {rel_path} -> {target_file}: {exc}")
            
            except Exception as exc:
                print(f"\n[ERROR] Lỗi khi xử lý {logo_file}: {exc}")
    
    print(f"\n[INFO] Tổng số file đã thay thế: {replaced_count} | Bỏ qua (không tìm thấy đích): {missing_count} | Bỏ qua (không có thư mục đích): {skipped_count}")


def _resolve_settings_hero_bundle() -> str | None:
    """Locate ``bin/settings_hero`` across known project root candidates."""
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], "bin", "settings_hero"))
    _here = os.path.abspath(__file__)
    base = os.path.dirname(_here)
    for _ in range(3):
        candidates.append(os.path.join(base, "bin", "settings_hero"))
        base = os.path.dirname(base)
    return next((p for p in candidates if os.path.isdir(p)), None)


def _handle_my_device_hero_bg(work_dir: str, settings) -> None:
    """Install ColorOS-style animated Hero background into My Device (Settings_apk_src).

    Supports both Android 16 (``@id/bgEffectView`` + ``startRuntimeShader(Z)V``)
    and Android 15 (``@id/renderViewLayout`` + ``startRuntimeShader()V``).
    """
    import json as _json
    import re as _re

    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    print("\n[INFO] Đang cài đặt nền Hero động cho Thiết bị của tôi...")

    bundle_root = _resolve_settings_hero_bundle()
    if bundle_root is None:
        print("\n[ERROR] Không tìm thấy thư mục bin/settings_hero - hủy patch")
        return

    src_assets_dir = os.path.join(bundle_root, "assets")
    src_smali_dir = os.path.join(bundle_root, "smali", "com", "android", "settings", "device")
    required_assets = (
        "ur_hero_bg.mp4",
        "ur_hero_first_frame.webp",
        "ur_hero_last_frame.webp",
    )
    missing_assets = [fn for fn in required_assets if not os.path.isfile(os.path.join(src_assets_dir, fn))]
    if missing_assets or not os.path.isfile(os.path.join(src_smali_dir, "UrHeroBgView.smali")):
        print(f"\n[ERROR] Thiếu file trong bin/settings_hero (assets={missing_assets}) - hủy patch")
        return

    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    if not os.path.isdir(settings_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return

    layout_path = os.path.join(
        settings_src_dir, "resources", "package_1", "res", "layout", "layout_my_device_bg.xml"
    )
    smali_root = os.path.join(settings_src_dir, "smali")
    if not os.path.isfile(layout_path) or not os.path.isdir(smali_root):
        print(f"\n[ERROR] Thiếu layout_my_device_bg.xml hoặc thư mục smali trong {settings_src_dir}")
        return

    # 1. Copy hero MP4 + poster frames to root/assets/
    dst_assets_dir = os.path.join(settings_src_dir, "root", "assets")
    os.makedirs(dst_assets_dir, exist_ok=True)
    for fn in required_assets:
        shutil.copy2(os.path.join(src_assets_dir, fn), os.path.join(dst_assets_dir, fn))
    print(f"\n[OK] Đã copy {len(required_assets)} file hero media -> {dst_assets_dir}")

    # 2. Ensure .mp4 and .webp are stored uncompressed in uncompressed-files.json
    uncompressed_json = os.path.join(settings_src_dir, "uncompressed-files.json")
    if os.path.isfile(uncompressed_json):
        try:
            with open(uncompressed_json, "r", encoding="utf-8", errors="ignore") as fh:
                uc_data = _json.load(fh)
            exts = uc_data.get("extensions")
            if isinstance(exts, list):
                changed_uc = False
                for ext in (".mp4", ".webp"):
                    if ext not in exts:
                        exts.append(ext)
                        changed_uc = True
                if changed_uc:
                    exts.sort()
                    with open(uncompressed_json, "w", encoding="utf-8") as fh:
                        _json.dump(uc_data, fh, indent=2)
                    print("\n[OK] Đã bổ sung .mp4/.webp vào uncompressed-files.json")
        except Exception as exc:
            print(f"\n[WARN] Không cập nhật được uncompressed-files.json: {exc}")

    # 3. Clean stale UrHeroBgView*.smali across all dex dirs, then copy into highest classes*
    dex_dirs = []
    for entry in os.listdir(smali_root):
        full = os.path.join(smali_root, entry)
        if not os.path.isdir(full) or not entry.startswith("classes"):
            continue
        dev_dir = os.path.join(full, "com", "android", "settings", "device")
        if os.path.isdir(dev_dir):
            for fn in os.listdir(dev_dir):
                if fn.startswith("UrHeroBgView") and fn.endswith(".smali"):
                    try:
                        os.remove(os.path.join(dev_dir, fn))
                    except OSError:
                        pass
        suffix = entry[len("classes"):]
        order = 1 if suffix == "" else (int(suffix) if suffix.isdigit() else 0)
        dex_dirs.append((order, entry, full))

    if not dex_dirs:
        print(f"\n[ERROR] Không tìm thấy thư mục classes* trong {smali_root}")
        return
    dex_dirs.sort()
    _, target_dex_name, target_dex_root = dex_dirs[-1]
    target_dev_dir = os.path.join(target_dex_root, "com", "android", "settings", "device")
    os.makedirs(target_dev_dir, exist_ok=True)
    smali_count = 0
    for fn in sorted(os.listdir(src_smali_dir)):
        if fn.startswith("UrHeroBgView") and fn.endswith(".smali"):
            shutil.copy2(os.path.join(src_smali_dir, fn), os.path.join(target_dev_dir, fn))
            smali_count += 1
    print(f"\n[OK] Đã chép {smali_count} file UrHeroBgView*.smali -> {target_dex_name}")

    # 4. Patch layout_my_device_bg.xml (A16 vs A15 aware, idempotent)
    with open(layout_path, "r", encoding="utf-8", errors="ignore") as fh:
        layout_txt = fh.read()
    if "com.android.settings.device.UrHeroBgView" in layout_txt:
        print("\n[SKIP] layout_my_device_bg.xml đã được patch trước đó")
    elif "@id/bgEffectView" in layout_txt:
        new_layout = (
            "<?xml version='1.0' encoding='utf-8' ?>\n"
            '<com.android.settings.device.UrHeroBgView android:id="@id/bgEffectView"\n'
            '              android:layout_width="fill_parent"\n'
            '              android:layout_height="fill_parent" xmlns:android="http://schemas.android.com/apk/res/android" />\n'
        )
        with open(layout_path, "w", encoding="utf-8") as fh:
            fh.write(new_layout)
        print("\n[OK] Đã patch layout_my_device_bg.xml (A16 bgEffectView)")
    elif "@id/renderViewLayout" in layout_txt:
        new_layout = (
            "<?xml version='1.0' encoding='utf-8' ?>\n"
            '<FrameLayout android:layout_width="fill_parent"\n'
            '             android:layout_height="fill_parent" xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '  <com.android.settings.device.UrHeroBgView android:id="@id/bgEffectView"\n'
            '                android:layout_width="fill_parent"\n'
            '                android:layout_height="fill_parent" />\n'
            '  <com.android.settings.device.RenderViewLayout android:id="@id/renderViewLayout"\n'
            '                        android:visibility="gone"\n'
            '                        android:layout_width="0.0dp"\n'
            '                        android:layout_height="0.0dp" />\n'
            "</FrameLayout>\n"
        )
        with open(layout_path, "w", encoding="utf-8") as fh:
            fh.write(new_layout)
        print("\n[OK] Đã patch layout_my_device_bg.xml (A15 renderViewLayout compat)")
    else:
        print("\n[WARN] Không nhận diện được layout_my_device_bg.xml - bỏ qua sửa XML")

    # 5. Stub startRuntimeShader in MiuiMyDeviceSettings.smali so old shader doesn't conflict
    my_device_smali = _find_smali(smali_root, "MiuiMyDeviceSettings.smali")
    if not my_device_smali or not os.path.isfile(my_device_smali):
        print("\n[WARN] Không tìm thấy MiuiMyDeviceSettings.smali - bỏ qua stub startRuntimeShader")
        return

    with open(my_device_smali, "r", encoding="utf-8", errors="ignore") as fh:
        smali_txt = fh.read()
    m_method = _re.search(
        r"(\.method\s+private\s+startRuntimeShader\((?:Z)?\)V\s*\r?\n)(.*?)(\.end method)",
        smali_txt,
        _re.DOTALL,
    )
    if m_method is None:
        print("\n[WARN] Không tìm thấy startRuntimeShader trong MiuiMyDeviceSettings.smali")
        return

    body_norm = "\n".join(ln.strip() for ln in m_method.group(2).splitlines() if ln.strip())
    if body_norm == ".locals 0\nreturn-void":
        print("\n[SKIP] MiuiMyDeviceSettings.smali: startRuntimeShader đã được stub trước đó")
        return

    stub_body = "    .locals 0\n\n    return-void\n"
    new_smali = smali_txt[:m_method.start(2)] + stub_body + smali_txt[m_method.end(2):]
    with open(my_device_smali, "w", encoding="utf-8") as fh:
        fh.write(new_smali)
    print("\n[OK] Đã stub startRuntimeShader trong MiuiMyDeviceSettings.smali")


def _resolve_settings_account_banner_bundle() -> str | None:
    """Locate ``bin/settings_account_banner`` across known project root candidates."""
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], "bin", "settings_account_banner"))
    _here = os.path.abspath(__file__)
    base = os.path.dirname(_here)
    for _ in range(3):
        candidates.append(os.path.join(base, "bin", "settings_account_banner"))
        base = os.path.dirname(base)
    return next((p for p in candidates if os.path.isdir(p)), None)


def _handle_my_account_banner(work_dir: str, settings) -> None:
    """Install HyperUR Account banner (``KaoriAccountCard``) into Settings homepage.

    Copies ``Evolve-Sans-Bold.otf`` to ``root/assets/fonts/``, stages
    ``com/android/settings/vie/extra/*.smali`` into the highest ``smali/classes*``
    dex directory, and patches ``viewType == 6`` (``mi_account_settings``) inside
    ``MiuiSettings$HeaderAdapter.onCreateViewHolder``.
    """
    import re as _re

    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    print("\n[INFO] Đang cài đặt banner Tài khoản Mi (HyperUR)...")

    bundle_root = _resolve_settings_account_banner_bundle()
    if bundle_root is None:
        print("\n[ERROR] Không tìm thấy thư mục bin/settings_account_banner - hủy patch")
        return

    src_font = os.path.join(bundle_root, "assets", "fonts", "Evolve-Sans-Bold.otf")
    src_smali_dir = os.path.join(bundle_root, "smali", "com", "android", "settings", "vie", "extra")
    if not os.path.isfile(src_font) or not os.path.isfile(os.path.join(src_smali_dir, "KaoriAccountCard.smali")):
        print("\n[ERROR] Thiếu Evolve-Sans-Bold.otf hoặc KaoriAccountCard.smali trong bin/settings_account_banner - hủy patch")
        return

    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    smali_root = os.path.join(settings_src_dir, "smali")
    if not os.path.isdir(settings_src_dir) or not os.path.isdir(smali_root):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return

    # 1. Copy Evolve-Sans-Bold.otf -> root/assets/fonts/
    dst_font_dir = os.path.join(settings_src_dir, "root", "assets", "fonts")
    os.makedirs(dst_font_dir, exist_ok=True)
    shutil.copy2(src_font, os.path.join(dst_font_dir, "Evolve-Sans-Bold.otf"))
    print(f"\n[OK] Đã copy Evolve-Sans-Bold.otf -> {dst_font_dir}")

    # 2. Remove stale vie/extra smali across all dex dirs, then copy into highest classes*
    bundle_smali_files = sorted(fn for fn in os.listdir(src_smali_dir) if fn.endswith(".smali"))
    dex_dirs = []
    for entry in os.listdir(smali_root):
        full = os.path.join(smali_root, entry)
        if not os.path.isdir(full) or not entry.startswith("classes"):
            continue
        vie_extra_dir = os.path.join(full, "com", "android", "settings", "vie", "extra")
        if os.path.isdir(vie_extra_dir):
            for fn in bundle_smali_files:
                stale = os.path.join(vie_extra_dir, fn)
                if os.path.isfile(stale):
                    try:
                        os.remove(stale)
                    except OSError:
                        pass
        suffix = entry[len("classes"):]
        order = 1 if suffix == "" else (int(suffix) if suffix.isdigit() else 0)
        dex_dirs.append((order, entry, full))

    if not dex_dirs:
        print(f"\n[ERROR] Không tìm thấy thư mục classes* trong {smali_root}")
        return
    dex_dirs.sort()
    _, target_dex_name, target_dex_root = dex_dirs[-1]
    target_vie_dir = os.path.join(target_dex_root, "com", "android", "settings", "vie", "extra")
    os.makedirs(target_vie_dir, exist_ok=True)
    for fn in bundle_smali_files:
        shutil.copy2(os.path.join(src_smali_dir, fn), os.path.join(target_vie_dir, fn))
    print(f"\n[OK] Đã chép {len(bundle_smali_files)} file smali -> {target_dex_name}")

    # 3. Patch MiuiSettings$HeaderAdapter.onCreateViewHolder (viewType == 6)
    header_adapter_path = _find_smali(smali_root, "MiuiSettings$HeaderAdapter.smali")
    if not header_adapter_path or not os.path.isfile(header_adapter_path):
        print("\n[ERROR] Không tìm thấy MiuiSettings$HeaderAdapter.smali trong Settings_apk_src")
        return

    with open(header_adapter_path, "r", encoding="utf-8", errors="ignore") as fh:
        smali_txt = fh.read()

    method_re = _re.compile(
        r"(\.method\s+public\s+onCreateViewHolder\(Landroid/view/ViewGroup;I\)Lcom/android/settings/MiuiSettings\$HeaderViewHolder;[^\n]*\r?\n)(.*?)(\.end method)",
        _re.DOTALL,
    )
    m_method = method_re.search(smali_txt)
    if m_method is None:
        print("\n[WARN] Không tìm thấy method onCreateViewHolder trong MiuiSettings$HeaderAdapter.smali")
        return

    method_body = m_method.group(2)
    if "Lcom/android/settings/vie/extra/KaoriAccountCard;->createView" in method_body:
        print("\n[SKIP] MiuiSettings$HeaderAdapter.smali đã được patch my_account_banner trước đó")
        return

    m_cond = _re.search(
        r"const/4\s+(v\d+),\s+0x6\s*\r?\n(?:\s*\.line\s+\d+\s*\r?\n|\s*)*if-eq\s+p2,\s+\1,\s+(:[A-Za-z0-9_]+)",
        method_body,
    )
    if m_cond is None:
        print("\n[WARN] Không tìm thấy nhánh viewType == 6 trong onCreateViewHolder")
        return

    branch_label = m_cond.group(2)
    m_label = _re.search(
        rf"^[ \t]*{_re.escape(branch_label)}[ \t]*\r?\n",
        method_body[m_cond.end():],
        _re.MULTILINE,
    )
    if m_label is None:
        print(f"\n[WARN] Không tìm thấy nhãn {branch_label} trong onCreateViewHolder")
        return

    branch_abs_start = m_cond.end() + m_label.start()
    branch_tail = method_body[branch_abs_start:]
    m_end = _re.search(
        r"invoke-direct\s+\{[^}]*,\s*(v\d+)\},\s*Lcom/android/settings/MiuiSettings\$HeaderAdapter;->setExtraParams\(Landroid/view/ViewGroup;ILandroid/view/View;\)V\s*\r?\n\s*goto\s+(:[A-Za-z0-9_]+)",
        branch_tail,
    )
    if m_end is None:
        print(f"\n[WARN] Không tìm thấy setExtraParams + goto kết thúc nhánh {branch_label}")
        return

    view_reg = m_end.group(1)
    end_label = m_end.group(2)
    branch_abs_end = branch_abs_start + m_end.end()

    replacement = (
        f"    {branch_label}\n"
        "    invoke-static {p1}, Lcom/android/settings/vie/extra/KaoriAccountCard;->createView(Landroid/view/ViewGroup;)Landroid/view/View;\n\n"
        f"    move-result-object {view_reg}\n\n"
        f"    goto {end_label}"
    )
    new_body = method_body[:branch_abs_start] + replacement + method_body[branch_abs_end:]
    new_smali = smali_txt[:m_method.start(2)] + new_body + smali_txt[m_method.end(2):]
    with open(header_adapter_path, "w", encoding="utf-8") as fh:
        fh.write(new_smali)
    print(f"\n[OK] Đã patch MiuiSettings$HeaderAdapter.smali ({branch_label} -> KaoriAccountCard)")


def _handle_screen_never_timeout(work_dir: str, settings) -> None:
    """Patch KeyguardTimeoutListPreference.smali to switch from OLED to LCD mode.
    
    This handler finds "KeyguardTimeoutListPreference.smali" in Settings_apk_src,
    locates the line 'const-string/jumbo p2, "oled"' and changes it to
    'const-string/jumbo p2, "lcd"' to use KeyguardTimeoutListPreference
    suitable for LCD screens (screen never timeout).
    
    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    import glob
    
    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    
    print("\n[INFO] Đang sửa KeyguardTimeoutListPreference.smali (oled -> lcd)...")
    
    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    if not os.path.isdir(settings_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return
    
    # Find KeyguardTimeoutListPreference.smali
    pattern = os.path.join(settings_src_dir, "**", "KeyguardTimeoutListPreference.smali")
    smali_files = sorted(glob.glob(pattern, recursive=True))
    
    if not smali_files:
        print(f"\n[ERROR] Không tìm thấy file KeyguardTimeoutListPreference.smali trong {settings_src_dir}")
        return
    
    old_string = 'const-string/jumbo p2, "oled"'
    new_string = 'const-string/jumbo p2, "lcd"'
    
    total_replaced = 0
    for smali_file in smali_files:
        try:
            with open(smali_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as exc:
            print(f"\n[ERROR] Lỗi khi đọc {smali_file}: {exc}")
            continue
        
        if old_string not in content:
            print(f"\n[WARN] Không tìm thấy '{old_string}' trong {smali_file}, bỏ qua")
            continue
        
        try:
            new_content = content.replace(old_string, new_string)
            with open(smali_file, 'w', encoding='utf-8', errors='ignore') as f:
                f.write(new_content)
            replaced_count = content.count(old_string)
            total_replaced += replaced_count
            print(f"\n[OK] Đã sửa {replaced_count} dòng trong {os.path.basename(smali_file)}")
        except Exception as exc:
            print(f"\n[ERROR] Lỗi khi ghi {smali_file}: {exc}")
    
    print(f"\n[INFO] Tổng số dòng đã sửa: {total_replaced}")


def _handle_google_show_up(work_dir: str, settings) -> None:
    """Force miui.os.Build.IS_GLOBAL_BUILD to always = true (0x1) in Settings.apk.
    
    This handler patches the smali file Settings_apk_src/smali/classes3/com/android/settings/MiuiSettings.smali:
    right after the line 'sget-boolean v0, Lmiui/os/Build;->IS_GLOBAL_BUILD:Z'
    inserts the line 'const/4 v0, 0x1' to force Google ShowUp/AppStore to appear.
    
    Idempotent: if the line 'const/4 v0, 0x1' already appears right after target, skip.
    
    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    import glob
    
    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    
    print("\n[INFO] Đang ép IS_GLOBAL_BUILD = true trong MiuiSettings.smali...")
    
    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    if not os.path.isdir(settings_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return
    
    # Try standard path first
    smali_path = os.path.join(settings_src_dir, "smali", "classes3", "com", "android", "settings", "MiuiSettings.smali")
    
    # If not found, search recursively
    if not os.path.isfile(smali_path):
        pattern = os.path.join(settings_src_dir, "**", "MiuiSettings.smali")
        candidates = sorted(glob.glob(pattern, recursive=True))
        if not candidates:
            print(f"\n[WARN] Không tìm thấy MiuiSettings.smali trong {settings_src_dir} - bỏ qua")
            return
        smali_path = candidates[0]
    
    target_line = "sget-boolean v0, Lmiui/os/Build;->IS_GLOBAL_BUILD:Z"
    insert_line = "const/4 v0, 0x1"
    guard_text = f"{target_line}\n    {insert_line}"
    
    try:
        with open(smali_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {smali_path}: {exc}")
        return
    
    # Check if already patched
    if guard_text in content:
        print(f"\n[OK] Đã có '{insert_line}' sau '{target_line}' trong {os.path.basename(smali_path)} - giữ nguyên")
        return
    
    # Insert the line
    try:
        lines = content.splitlines(keepends=True)
        
        # Find target line
        target_idx = -1
        for idx, line in enumerate(lines):
            if target_line in line:
                target_idx = idx
                break
        
        if target_idx == -1:
            print(f"\n[ERROR] Không tìm thấy dòng target trong {os.path.basename(smali_path)}: {target_line}")
            return
        
        # Get indentation from target line
        indent = ""
        for ch in lines[target_idx]:
            if ch in (" ", "\t"):
                indent += ch
            else:
                break
        
        # Prepare insert line with proper indentation and newline
        insert_with_indent = indent + insert_line
        if not insert_with_indent.endswith("\n"):
            insert_with_indent += "\n"
        
        # Insert after target line
        insert_pos = target_idx + 1
        lines.insert(insert_pos, insert_with_indent)
        
        # Write back
        with open(smali_path, 'w', encoding='utf-8', errors='ignore') as f:
            f.writelines(lines)
        
        print(f"\n[OK] Đã chèn '{insert_line}' sau '{target_line}' trong {os.path.basename(smali_path)}")
    
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi patch {os.path.basename(smali_path)}: {exc}")

def _handle_device_spes_info(work_dir: str, settings) -> None:
    """Patch DeviceParamsInitHelper.smali: force langType = zhCN in 3 methods.
    
    This handler performs multiple patches:
    1. DeviceParamsInitHelper.smali: Force zhCN locale in initCameraParams, initDeviceParams, initSoundParams
    2. ParseMiShopDataUtils.smali: Translate Chinese device specs to Vietnamese in getItemTitle
    3. DeviceBasicInfoPresenter.smali: Change CPU info source to ro.soc.model in initData
    
    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    import re
    import glob
    
    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    
    print("\n[INFO] Đang patch device_spes_info...")
    
    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    if not os.path.isdir(settings_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return
    
    # PART 1: DeviceParamsInitHelper.smali
    pattern = os.path.join(settings_src_dir, "**", "DeviceParamsInitHelper.smali")
    candidates = sorted(glob.glob(pattern, recursive=True))
    
    if not candidates:
        print("\n[WARN] Không tìm thấy DeviceParamsInitHelper.smali trong Settings_apk_src")
    else:
        target_file = candidates[0]
        try:
            with open(target_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            lines = content.splitlines(keepends=True)
            
            # Config for 3 methods: (method_pattern, register_to_use_after_removal)
            method_specs = [
                (r"\.method\s+public\s+initCameraParams\(Z\)V", "p1"),
                (r"\.method\s+public\s+initDeviceParams\(Z\)V", "v1"),
                (r"\.method\s+public\s+initSoundParams\(\)V", "v1"),
            ]
            
            invoke_static_re = re.compile(
                r"invoke-static\s*\{\s*\}\s*,\s*Ljava/util/Locale;->getDefault\(\)Ljava/util/Locale;"
            )
            lang_type_re = re.compile(r'const-string\s+\S+,\s*"langType"')
            
            any_patched = False
            for method_pattern, reg in method_specs:
                method_re = re.compile(method_pattern)
                
                # Find method
                method_start = -1
                method_end = -1
                for idx, line in enumerate(lines):
                    if method_start == -1:
                        if method_re.search(line):
                            method_start = idx
                        continue
                    if ".end method" in line:
                        method_end = idx
                        break
                
                if method_start == -1 or method_end == -1:
                    print(f"\n[WARN] Không tìm thấy method {method_pattern} trong {os.path.basename(target_file)}")
                    continue
                
                # Find invoke-static getDefault line in method
                start_idx = -1
                for idx in range(method_start + 1, method_end + 1):
                    if invoke_static_re.search(lines[idx]):
                        start_idx = idx
                        break
                
                if start_idx == -1:
                    print(f"\n[WARN] Không tìm thấy invoke-static getDefault trong method {method_pattern}")
                    continue
                
                # Find const-string ... langType from start_idx onwards in method
                end_idx = -1
                for idx in range(start_idx, method_end + 1):
                    if lang_type_re.search(lines[idx]):
                        end_idx = idx
                        break
                
                if end_idx == -1:
                    print(f'\n[WARN] Không tìm thấy const-string "langType" trong method {method_pattern}')
                    continue
                
                # Replace entire [start_idx .. end_idx] with 2 new lines
                replacement = [
                    f'    const-string {reg}, "zhCN"\n',
                    "\n",
                    '    const-string v2, "langType"\n',
                ]
                lines[start_idx:end_idx + 1] = replacement
                any_patched = True
                method_name = method_pattern.split('(')[0].split()[-1]
                print(f"\n[OK] Đã patch method {method_name} -> zhCN")
            
            if any_patched:
                with open(target_file, 'w', encoding='utf-8', errors='ignore') as f:
                    f.writelines(lines)
                print(f"\n[OK] Đã ghi {os.path.basename(target_file)}: device_spes_info")
        
        except Exception as exc:
            print(f"\n[ERROR] Lỗi khi patch device_spes_info: {exc}")
    
    # PART 2: ParseMiShopDataUtils.smali - getItemTitle
    _patch_parse_mi_shop_data_utils(settings_src_dir)
    
    # PART 3: DeviceBasicInfoPresenter.smali - initData
    _patch_device_basic_info_presenter(settings_src_dir)


def _patch_parse_mi_shop_data_utils(settings_src_dir: str) -> None:
    """Patch ParseMiShopDataUtils.smali getItemTitle method to translate Chinese to Vietnamese."""
    import re
    import glob
    
    pattern = os.path.join(settings_src_dir, "**", "ParseMiShopDataUtils.smali")
    mi_shop_candidates = sorted(glob.glob(pattern, recursive=True))
    
    if not mi_shop_candidates:
        return
    
    mi_shop_file = mi_shop_candidates[0]
    try:
        with open(mi_shop_file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        mi_lines = content.splitlines(keepends=True)
        
        get_item_re = re.compile(
            r"\.method\s+public\s+static\s+getItemTitle\(Lorg/json/JSONObject;\)Ljava/lang/String;"
        )
        start_m = -1
        end_m = -1
        for idx, line in enumerate(mi_lines):
            if start_m == -1:
                if get_item_re.search(line):
                    start_m = idx
                continue
            if ".end method" in line:
                end_m = idx
                break
        
        if start_m == -1 or end_m == -1:
            print(f"\n[WARN] Không tìm thấy method getItemTitle trong {os.path.basename(mi_shop_file)}")
            return
        
        method_str = "".join(mi_lines[start_m:end_m + 1])
        if "device_spes_patched_v2" in method_str:
            print(f"\n[OK] Bỏ qua {os.path.basename(mi_shop_file)}: đã patch getItemTitle trước đó")
            return
        
        # Step 1: Change .locals 1 -> .locals 2
        for idx in range(start_m + 1, end_m + 1):
            if re.match(r"\s*\.locals\s+1\b", mi_lines[idx]):
                indent = mi_lines[idx][:len(mi_lines[idx]) - len(mi_lines[idx].lstrip())]
                mi_lines[idx] = f"{indent}.locals 2\n"
                break
        
        # Step 2: After "move-result-object p0" insert Chinese switch block
        move_result_idx = -1
        move_re = re.compile(r"move-result-object\s+p0\b")
        for idx in range(start_m + 1, end_m + 1):
            if move_re.search(mi_lines[idx]):
                move_result_idx = idx
                break
        
        if move_result_idx == -1:
            print(f"\n[WARN] Không tìm thấy move-result-object p0 trong getItemTitle")
            return
        
        cn_block = [
            '    const-string v0, "\u5904\u7406\u5668"\n',
            "\n",
            '    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n',
            "\n",
            "    move-result v1\n",
            "\n",
            "    if-eqz v1, :cond_0\n",
            "\n",
            '    const-string v0, "B\u1ed9 vi x\u1eed l\u00fd"\n',
            "\n",
            "    return-object v0\n",
            "\n",
            "    :cond_0\n",
            '    const-string v0, "\u8fd0\u884c\u5185\u5b58"\n',
            "\n",
            '    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n',
            "\n",
            "    move-result v1\n",
            "\n",
            "    if-eqz v1, :cond_1\n",
            "\n",
            '    const-string v0, "RAM"\n',
            "\n",
            "    return-object v0\n",
            "\n",
            "    :cond_1\n",
            '    const-string v0, "\u7535\u6c60\u5bb9\u91cf"\n',
            "\n",
            '    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n',
            "\n",
            "    move-result v1\n",
            "\n",
            "    if-eqz v1, :cond_2\n",
            "\n",
            '    const-string v0, "Dung l\u01b0\u1ee3ng pin"\n',
            "\n",
            "    return-object v0\n",
            "\n",
            "    :cond_2\n",
            '    const-string v0, "\u5206\u8fa8\u7387"\n',
            "\n",
            '    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n',
            "\n",
            "    move-result v1\n",
            "\n",
            "    if-eqz v1, :cond_3\n",
            "\n",
            '    const-string v0, "\u0110\u1ed9 ph\u00e2n gi\u1ea3i"\n',
            "\n",
            "    return-object v0\n",
            "\n",
            "    :cond_3\n",
            '    const-string v0, "\u5c4f\u5e55\u5c3a\u5bf8"\n',
            "\n",
            '    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n',
            "\n",
            "    move-result v1\n",
            "\n",
            "    if-eqz v1, :cond_4\n",
            "\n",
            '    const-string v0, "K\u00edch th\u01b0\u1edbc m\u00e0n h\u00ecnh"\n',
            "\n",
            "    return-object v0\n",
            "\n",
            "    :cond_4\n",
        ]
        
        # Insert block and marker
        mi_lines[move_result_idx + 1:move_result_idx + 1] = cn_block
        mi_lines.insert(start_m + 1, "    # device_spes_patched_v2\n")
        
        with open(mi_shop_file, 'w', encoding='utf-8', errors='ignore') as f:
            f.writelines(mi_lines)
        
        print(f"\n[OK] Đã patch {os.path.basename(mi_shop_file)}: getItemTitle (zh-CN locale)")
    
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi patch ParseMiShopDataUtils.smali: {exc}")


def _patch_device_basic_info_presenter(settings_src_dir: str) -> None:
    """Patch DeviceBasicInfoPresenter.smali initData method to use ro.soc.model for CPU."""
    import re
    import glob
    
    pattern = os.path.join(settings_src_dir, "**", "DeviceBasicInfoPresenter.smali")
    presenter_candidates = sorted(glob.glob(pattern, recursive=True))
    
    if not presenter_candidates:
        print("\n[WARN] Không tìm thấy DeviceBasicInfoPresenter.smali trong Settings_apk_src - bỏ qua")
        return
    
    presenter_file = presenter_candidates[0]
    try:
        with open(presenter_file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        pr_lines = content.splitlines(keepends=True)
        
        init_data_re = re.compile(
            r"\.method\s+private\s+initData\(Ljava/lang/String;Landroid/view/View\$OnClickListener;\)V"
        )
        ps = -1
        pe = -1
        for idx, line in enumerate(pr_lines):
            if ps == -1:
                if init_data_re.search(line):
                    ps = idx
                continue
            if ".end method" in line:
                pe = idx
                break
        
        if ps == -1 or pe == -1:
            print(f"\n[WARN] Không tìm thấy initData trong {os.path.basename(presenter_file)}")
            return
        
        method_str = "".join(pr_lines[ps:pe + 1])
        if "device_spes_cpu_patched" in method_str:
            print(f"\n[OK] Bỏ qua {os.path.basename(presenter_file)}: đã patch initData trước đó")
            return
        
        # Step 1: Change .locals 8 -> .locals 10
        for idx in range(ps + 1, pe + 1):
            if re.match(r"\s*\.locals\s+8\b", pr_lines[idx]):
                indent = pr_lines[idx][:len(pr_lines[idx]) - len(pr_lines[idx].lstrip())]
                pr_lines[idx] = f"{indent}.locals 10\n"
                break
        
        # Step 2: Find const-string v1, "cpu_item" and DeviceCardInfo setKey
        start3_idx = -1
        for idx in range(ps + 1, pe + 1):
            if re.search(r'const-string\s+v1,\s*"cpu_item"', pr_lines[idx]):
                start3_idx = idx
                break
        
        if start3_idx == -1:
            print(f"\n[WARN] Không tìm thấy dòng cpu_item trong {os.path.basename(presenter_file)}")
            return
        
        end3_idx = -1
        for idx in range(start3_idx + 1, pe + 1):
            if re.search(
                r"Lcom/android/settings/device/DeviceCardInfo;->"
                r"setKey\(Ljava/lang/String;\)V",
                pr_lines[idx],
            ):
                end3_idx = idx
                break
        
        if end3_idx == -1:
            print(f"\n[WARN] Không tìm thấy DeviceCardInfo setKey trong {os.path.basename(presenter_file)}")
            return
        
        new_block = [
            "    move-object v7, v1\n",
            "\n",
            '    const-string v1, "ro.soc.model"\n',
            "\n",
            '    const-string v8, ""\n',
            "\n",
            "    invoke-static {v1, v8}, Landroid/os/SystemProperties;->get(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n",
            "\n",
            "    move-result-object v1\n",
            "\n",
            "    invoke-static {v1}, Lcom/android/settings/device/ParseMiShopDataUtils;->setCpuInfo(Ljava/lang/String;)V\n",
            "\n",
            "    invoke-virtual {v6, v1}, Lcom/android/settings/device/DeviceCardInfo;->setValue(Ljava/lang/String;)V\n",
            "\n",
            "    .line 297\n",
            "\n",
            '    const-string/jumbo v8, "cpu_item"\n',
            "\n",
            "    invoke-virtual {v6, v8}, Lcom/android/settings/device/DeviceCardInfo;->setKey(Ljava/lang/String;)V\n",
        ]
        
        pr_lines[start3_idx:end3_idx + 1] = new_block
        pr_lines.insert(ps + 1, "    # device_spes_cpu_patched\n")
        
        with open(presenter_file, 'w', encoding='utf-8', errors='ignore') as f:
            f.writelines(pr_lines)
        
        print(f"\n[OK] Đã patch {os.path.basename(presenter_file)}: initData (cpu -> ro.soc.model)")
    
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi patch DeviceBasicInfoPresenter.smali: {exc}")
    
    # PART 2: Patch getLineNum() method
    _patch_device_basic_info_presenter_getlinenum(presenter_file)


def _patch_device_basic_info_presenter_getlinenum(presenter_file: str) -> None:
    """Patch DeviceBasicInfoPresenter.smali getLineNum() method to return 1.
    
    This changes the first move-result p0 instruction in getLineNum() method
    to const/4 p0, 0x1 to force the method to return 1 instead of the actual
    line count.
    
    Args:
        presenter_file: Path to DeviceBasicInfoPresenter.smali file
    """
    import re
    
    try:
        with open(presenter_file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        lines = content.splitlines(keepends=True)
        
        # Find method: .method private getLineNum()I
        getlinenum_re = re.compile(r"\.method\s+private\s+getLineNum\(\)I")
        method_start = -1
        method_end = -1
        
        for idx, line in enumerate(lines):
            if method_start == -1:
                if getlinenum_re.search(line):
                    method_start = idx
                continue
            if ".end method" in line:
                method_end = idx
                break
        
        if method_start == -1 or method_end == -1:
            print(f"\n[WARN] Không tìm thấy method getLineNum()I trong {os.path.basename(presenter_file)}")
            return
        
        # Check if already patched
        method_str = "".join(lines[method_start:method_end + 1])
        if "getlinenum_patched" in method_str:
            print(f"\n[OK] Bỏ qua {os.path.basename(presenter_file)}: đã patch getLineNum() trước đó")
            return
        
        # Find first "move-result p0" in the method
        move_result_idx = -1
        move_result_re = re.compile(r"move-result\s+p0\b")
        
        for idx in range(method_start + 1, method_end):
            if move_result_re.search(lines[idx]):
                move_result_idx = idx
                break
        
        if move_result_idx == -1:
            print(f"\n[WARN] Không tìm thấy 'move-result p0' trong method getLineNum()")
            return
        
        # Replace "move-result p0" with "const/4 p0, 0x1"
        indent = lines[move_result_idx][:len(lines[move_result_idx]) - len(lines[move_result_idx].lstrip())]
        lines[move_result_idx] = f"{indent}const/4 p0, 0x1\n"
        
        # Add marker comment at the beginning of method
        lines.insert(method_start + 1, "    # getlinenum_patched\n")
        
        # Write back to file
        with open(presenter_file, 'w', encoding='utf-8', errors='ignore') as f:
            f.writelines(lines)
        
        print(f"\n[OK] Đã patch {os.path.basename(presenter_file)}: getLineNum() -> return 1")
    
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi patch getLineNum() trong DeviceBasicInfoPresenter.smali: {exc}")


@animation
def _maybe_auto_debloat():
    """Run the auto debloat pass if the user has the toggle enabled.

    Centralised so every ``unpackrom`` branch (zip, kdz, tar, pac, ofp,
    ops, cpb, NTPI, generic) lands here with the same gating logic and
    error handling. The debloat pass deliberately runs *after* any
    auto_pack_framework chain — see ``unpackrom`` for the dispatch order.
    """
    if getattr(settings, 'auto_debloat', '0') != '1':
        return
    try:
        debloat_apps()
    except Exception as e:
        print(f'[auto_debloat] debloat_apps failed: {e}')


@animation
def _maybe_auto_pack_super(work_path: str, settings_obj):
    """Automatically pack super.img from available partition images.
    
    Called by the handler system after unpacking when auto_pack_super
    is enabled. Scans for available partition images in the project's
    Output directory and creates super.img using detected configuration
    from payload.bin or existing project metadata.
    
    Args:
        work_path: Project working directory path
        settings_obj: Settings object containing configuration
    
    Note:
        The auto_pack_super toggle is already checked by the caller,
        so this function runs unconditionally when invoked.
    """
    print("\n[INFO] Auto Pack Super: bắt đầu...")
    
    try:
        # Get the actual project root directory
        # current_work_path() might return Source/ depending on project_struct,
        # but we always need the root to find Output/
        if settings_obj.project_struct == 'single':
            work = work_path
        else:
            # In multi mode, work_path is already Source/, so go up one level
            if work_path.endswith(('Source', 'Source/', 'Source\\')):
                work = os.path.dirname(work_path.rstrip('/\\'))
            else:
                work = work_path
        
        print(f"[DEBUG] Project root: {work}")
        
        # Output directory is always at project_root/Output
        output_dir = os.path.join(work, 'Output')
        input_dir = output_dir  # Read .img from Output/
            
        # Create Output directory if it doesn't exist
        if not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir, exist_ok=True)
                print(f"[INFO] Đã tạo thư mục Output: {output_dir}")
            except Exception as e:
                print(f"[ERROR] Không thể tạo thư mục Output: {e}")
                return
        
        # Verify input directory exists
        if not os.path.isdir(input_dir):
            print(f"[WARN] Thư mục {input_dir} không tồn tại")
            return
        
        print(f"[INFO] Quét partition images trong: {input_dir}")
        print(f"[INFO] Super.img sẽ được lưu vào: {output_dir}")
        
        # Scan for available .img files in INPUT directory
        available_parts = []
        for file_name in os.listdir(input_dir):
            if file_name.endswith(".img") and file_name != "super.img":
                img_path = os.path.join(input_dir, file_name)
                if is_empty_img(img_path):
                    continue
                if gettype(img_path) in ["ext", "erofs", "f2fs", "sparse"]:
                    part_name = file_name[:-4]
                    # Remove _a/_b suffix for compatibility
                    if part_name.endswith('_a') or part_name.endswith('_b'):
                        base_name = part_name[:-2]
                        if base_name not in available_parts:
                            available_parts.append(base_name)
                    else:
                        available_parts.append(part_name)
        
        if not available_parts:
            print(f"[WARN] Không tìm thấy partition images hợp lệ trong {input_dir}, bỏ qua")
            return
        
        print(f"[INFO] Tìm thấy {len(available_parts)} partitions: {', '.join(available_parts)}")
        
        # Try to load super info from payload.bin
        group_name = "qti_dynamic_partitions"
        super_size = 9126805504  # Default ~8.5GB
        super_type = 2  # Virtual-ab by default
        
        payload_source = _find_payload_in_dir(work)
        if payload_source:
            try:
                print(f"[INFO] Đang đọc metadata từ {os.path.basename(payload_source)}...")
                info = get_super_info(payload_source)
                if info:
                    group_name = info.get('name', group_name)
                    super_size = info.get('physical_size', super_size)
                    print(f"[INFO] Metadata: group={group_name}, size={super_size}")
                else:
                    print("[WARN] Không tìm thấy metadata trong payload, dùng giá trị mặc định")
            except Exception as e:
                print(f"[WARN] Lỗi khi đọc payload: {e}, dùng giá trị mặc định")
        else:
            # Try to read from parts_info
            parts_info = os.path.join(work, "config", "parts_info")
            if os.path.exists(parts_info):
                try:
                    data = JsonEdit(parts_info).read().get('super_info')
                    if data:
                        for i in data.get('block_devices', []):
                            if isinstance(i.get('size'), int):
                                super_size = i.get('size', super_size)
                        for i in data.get('group_table', []):
                            name = i.get('name')
                            if isinstance(name, str) and name != 'default':
                                group_name = name
                        print(f"[INFO] Đọc từ parts_info: group={group_name}, size={super_size}")
                except Exception as e:
                    print(f"[WARN] Lỗi khi đọc parts_info: {e}, dùng giá trị mặc định")
        
        # Verify total size
        total_size = 0
        for part in available_parts:
            img_path = os.path.join(input_dir, f"{part}.img")
            if os.path.exists(img_path):
                total_size += os.path.getsize(img_path)
        
        if total_size > super_size:
            print(f"[WARN] Tổng kích thước partitions ({total_size}) > super size ({super_size})")
            # Auto-adjust super size
            super_size = int(total_size * 1.1)  # Add 10% buffer
            print(f"[INFO] Tự động điều chỉnh super size thành {super_size}")
        
        # Pack super.img
        print(f"[INFO] Đang đóng gói super.img...")
        result = pack_super(
            sparse=True,  # Always create sparse image
            group_name=group_name,
            size=super_size,
            super_type=super_type,
            part_list=available_parts,
            del_=False,  # Don't delete source files in auto mode
            attrib='readonly',
            output_dir=output_dir,  # Where to save super.img
            work=work,              # Project root
            input_dir=input_dir,    # Where to read partition .img files
            block_device_name='super'
        )
        
        if result:
            super_img_path = os.path.join(output_dir, 'super.img')
            print(f"[OK] Auto Pack Super: hoàn tất - {super_img_path}")
            
            # Delete all other files in output_dir, keep only super.img
            try:
                for item in os.listdir(output_dir):
                    item_path = os.path.join(output_dir, item)
                    if item != 'super.img':
                        if os.path.isfile(item_path):
                            os.remove(item_path)
                            print(f"[OK] Đã xóa file: {item}")
                        elif os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                            print(f"[OK] Đã xóa thư mục: {item}")
                
                # Rename output_dir to HyperUR
                parent_dir = os.path.dirname(output_dir)
                new_dir_name = os.path.join(parent_dir, 'HyperUR')
                
                # If HyperUR already exists, remove it first
                if os.path.exists(new_dir_name):
                    shutil.rmtree(new_dir_name)
                    print(f"[OK] Đã xóa thư mục cũ: HyperUR")
                
                os.rename(output_dir, new_dir_name)
                print(f"[OK] Đã đổi tên thư mục thành: HyperUR")
                print(f"[OK] Đường dẫn cuối cùng: {os.path.join(new_dir_name, 'super.img')}")
            except Exception as e:
                print(f"[WARN] Lỗi khi dọn dẹp/đổi tên: {e}")
        else:
            print("[ERROR] Auto Pack Super: thất bại")
    
    except Exception as e:
        print(f'[ERROR] Auto Pack Super failed: {e}')
        logging.exception('_maybe_auto_pack_super')


def _maybe_auto_remove_source(work_path: str, settings_obj):
    """Remove Source directory after packing super.img.
    
    This function deletes the Source directory in the project to save disk space
    after the super.img has been successfully created.
    
    Args:
        work_path: Project root directory path (may include /Source/ suffix)
        settings_obj: Settings object (unused but required by handler signature)
    """
    try:
        # work_path may already end with /Source/ or /Source
        # Normalize to get the actual Source directory path
        work_path_clean = work_path.rstrip('/\\')
        if work_path_clean.endswith('Source'):
            source_dir = work_path_clean
        else:
            source_dir = os.path.join(work_path_clean, "Source")
        
        if not os.path.exists(source_dir):
            print("[INFO] Auto Remove Source: Thư mục Source không tồn tại")
            return
        
        if not os.path.isdir(source_dir):
            print("[WARN] Auto Remove Source: Source không phải là thư mục")
            return
        
        print(f"[INFO] Đang xóa thư mục Source: {source_dir}")
        
        # Use Windows CMD to remove directory recursively
        import subprocess
        # Get parent directory (project root)
        parent_dir = os.path.dirname(source_dir)
        result = subprocess.run(
            ["cmd", "/c", "rd", "/s", "/q", "Source"],
            cwd=parent_dir,
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("[OK] Auto Remove Source: Đã xóa thư mục Source thành công")
        else:
            print(f"[ERROR] Auto Remove Source: Lỗi khi xóa thư mục")
            if result.stderr:
                print(f"[ERROR] {result.stderr}")
    
    except Exception as e:
        print(f'[ERROR] Auto Remove Source failed: {e}')
        logging.exception('_maybe_auto_remove_source')


def _decrypt_resolve_partition_root(project_dir: str, partition_name: str):
    """Resolve partition root directory for the DECRYPT_ROM pipeline.

    Handles both direct layout (project/vendor) and nested layout (project/vendor/vendor).

    Renamed from ``_resolve_partition_root`` to avoid being shadowed by the
    same-named helper used inside :func:`apply_app_mod` (defined earlier in
    this module). Without the rename, the AppMod call ended up invoking this
    function and producing confusing ``[DECRYPT_ROM]`` log prefixes.

    Args:
        project_dir: Project directory path
        partition_name: Partition name (e.g., "vendor", "system")

    Returns:
        Path to partition root or None if not found
    """
    direct_root = os.path.join(project_dir, partition_name)
    nested_root = os.path.join(direct_root, partition_name)

    if os.path.isdir(nested_root):
        print(f"[DECRYPT_ROM] partition '{partition_name}' resolved (nested): {nested_root}")
        return nested_root
    if os.path.isdir(direct_root):
        print(f"[DECRYPT_ROM] partition '{partition_name}' resolved (direct): {direct_root}")
        return direct_root
    print(f"[DECRYPT_ROM] partition '{partition_name}' not found under {project_dir}")
    return None


def _resolve_partition_file(project_dir: str, partition_name: str, *parts):
    """Resolve a file path within a partition.
    
    Args:
        project_dir: Project directory path
        partition_name: Partition name (e.g., "vendor", "system")
        *parts: Path components relative to partition root
    
    Returns:
        Full path to the file or None if partition not found
    """
    partition_root = _decrypt_resolve_partition_root(project_dir, partition_name)
    if partition_root is None:
        print(f"[DECRYPT_ROM] partition '{partition_name}' not found — cannot resolve file")
        return None
    file_path = os.path.join(partition_root, *parts)
    print(f"[DECRYPT_ROM] resolved file: {file_path} (exists={os.path.isfile(file_path)})")
    return file_path


def decrypt_rom(project_dir: str):
    """Decrypt and modify ROM files for custom ROM building.
    
    This function performs the following modifications:
    1. Modifies fstab.qcom to remove encryption and AVB parameters
    2. Ensures ext4 mount options for erofs partitions
    3. Adds VM boot system entries
    4. Removes uninstall restrictions from mi_ext build.prop
    
    Args:
        project_dir: Path to the ROM project directory (usually contains Source/)
    """
    try:
        print("[DECRYPT_ROM] Bắt đầu decrypt ROM...")
        
        # Resolve Source directory
        source_dir = os.path.join(project_dir, "Source")
        if not os.path.isdir(source_dir):
            source_dir = project_dir
        
        print(f"[DECRYPT_ROM] source_dir={source_dir} (exists={os.path.isdir(source_dir)})")
        
        # 1. Modify fstab.qcom
        fstab_path = _resolve_partition_file(source_dir, "vendor", "etc", "fstab.qcom")
        if fstab_path and os.path.isfile(fstab_path):
            try:
                print(f"[DECRYPT_ROM] Đang xử lý fstab.qcom: {fstab_path}")
                with open(fstab_path, "r", encoding="utf-8", errors="ignore") as f:
                    fstab_content = f.read()
                
                # Tokens to remove
                to_remove = [
                    "avb=vbmeta_system,",
                    "avb_keys=/avb/q-gsi.avbpubkey:/avb/r-gsi.avbpubkey:/avb/s-gsi.avbpubkey:/avb/t-gsi.avbpubkey:/avb/u-gsi.avbpubkey",
                    "avb=vbmeta,",
                    "inlinecrypt,",
                    ",atgc,age_extent_cache",
                    "fileencryption=aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized+wrappedkey_v0,keydirectory=/metadata/vold/metadata_encryption,metadata_encryption=aes-256-xts:wrappedkey_v0,quota,",
                ]
                
                lines_in = fstab_content.splitlines(keepends=True)
                processed_lines = []
                target_line_substr = "/dev/block/bootdevice/by-name/userdata                  /data                  mifs"
                
                for line in lines_in:
                    # Skip userdata mifs line
                    if target_line_substr in line:
                        continue
                    
                    # Keep only camera overlay lines
                    if line.lstrip().startswith("overlay "):
                        if "camera" in line:
                            processed_lines.append(line)
                        continue
                    
                    # Remove encryption tokens
                    body = line.rstrip("\r\n")
                    newline = line[len(body):]
                    
                    for token in to_remove:
                        if token in body:
                            body = body.replace(token, "")
                    
                    # Clean up double commas
                    while ",," in body:
                        body = body.replace(",,", ",")
                    if body.endswith(","):
                        body = body[:-1]
                    
                    processed_lines.append(body + newline)
                
                new_fstab_content = "".join(processed_lines)
                lines = new_fstab_content.splitlines(keepends=True)
                
                # Helper function to ensure ext4 mount entries
                def _ensure_ext4_mount(current_lines, erofs_substr, ext4_line):
                    has_erofs = any(erofs_substr in ln for ln in current_lines)
                    if not has_erofs:
                        return current_lines
                    
                    ext4_tokens = ext4_line.split()
                    for ln in current_lines:
                        tokens = ln.split()
                        if len(tokens) >= 3 and tokens[0:3] == ext4_tokens[0:3]:
                            return current_lines
                    
                    new_lines = []
                    inserted = False
                    for ln in current_lines:
                        new_lines.append(ln)
                        if (not inserted) and (erofs_substr in ln):
                            new_lines.append(ext4_line + "\n")
                            inserted = True
                    return new_lines
                
                # Add ext4 mount entries for erofs partitions
                lines = _ensure_ext4_mount(
                    lines,
                    "system_ext                                              /system_ext            erofs",
                    "system_ext                                              /system_ext            ext4    ro,barrier=1,discard                                 wait,slotselect,logical,first_stage_mount",
                )
                lines = _ensure_ext4_mount(
                    lines,
                    "product                                                 /product               erofs",
                    "product                                                 /product               ext4    ro,barrier=1,discard                                 wait,slotselect,logical,first_stage_mount",
                )
                lines = _ensure_ext4_mount(
                    lines,
                    "vendor                                                  /vendor                erofs",
                    "vendor                                                  /vendor                ext4    ro,barrier=1,discard                                 wait,slotselect,logical,first_stage_mount",
                )
                lines = _ensure_ext4_mount(
                    lines,
                    "odm                                                     /odm                   erofs",
                    "odm                                                     /odm                   ext4    ro,barrier=1,discard                                 wait,slotselect,logical,first_stage_mount",
                )
                
                # Add VM boot system entries
                vm_bootsys_line = "/dev/block/bootdevice/by-name/vm-bootsys                /product/vm-system     ext4    ro,nosuid,nodev,barrier=1                            wait,slotselect\n"
                vm_persist_line = "/dev/block/bootdevice/by-name/vm-persist                /mnt/product/vm-persist     ext4    noatime,nosuid,nodev,barrier=1                  wait\n"
                
                def _ensure_line(current_lines, line_text):
                    if line_text in current_lines:
                        return current_lines
                    
                    new_lines = []
                    inserted = False
                    bluetooth_substr = "/dev/block/bootdevice/by-name/bluetooth"
                    for current_line in current_lines:
                        if (not inserted) and (bluetooth_substr in current_line):
                            new_lines.append(line_text)
                            inserted = True
                        new_lines.append(current_line)
                    
                    if not inserted:
                        new_lines.append(line_text)
                    return new_lines
                
                lines = _ensure_line(lines, vm_bootsys_line)
                lines = _ensure_line(lines, vm_persist_line)
                new_fstab_content = "".join(lines)
                
                # Write modified fstab
                if new_fstab_content != fstab_content:
                    with open(fstab_path, "w", encoding="utf-8", errors="ignore", newline="\n") as f:
                        f.write(new_fstab_content)
                    print("[DECRYPT_ROM] Đã chỉnh sửa fstab.qcom")
                else:
                    print("[DECRYPT_ROM] fstab.qcom không cần thay đổi")
                    
            except Exception as exc:
                print(f"[DECRYPT_ROM] Lỗi khi chỉnh sửa fstab.qcom: {exc}")
        else:
            print("[DECRYPT_ROM] Không tìm thấy fstab.qcom")

        print("[DECRYPT_ROM] Hoàn tất decrypt ROM")
        return True

    except Exception as e:
        print(f'[ERROR] Decrypt ROM failed: {e}')
        logging.exception('decrypt_rom')
        return False


def _maybe_auto_decrypt_rom(work_path: str, settings_obj):
    if getattr(settings, 'decrypt_rom', '0') != '1':
        return
    work = project_manger.current_work_path()
    if not work:
        return
    try:
        # work đã có /Source/ ở cuối, truyền project root cho decrypt_rom
        project_root = os.path.dirname(work.rstrip("/\\"))
        decrypt_rom(project_root)
    except Exception as e:
        print(f'[auto_decrypt_rom] decrypt_rom failed: {e}')



def real_fps(output_dir=None):
    """Patch SELinux policy để priv_app được phép đọc proc_stat/sysfs (hỗ trợ real FPS).

    Quy tắc được chèn vào `plat_sepolicy.cil` ngay sau dòng
    `(allow priv_app fuse_device (chr_file (read write)))`:
      - `proc_stat:file`: đọc `/proc/stat` (CPU stats cho FPS).
      - `vendor_sysfs_graphics:file`: đọc `/sys/class/graphics/*` và `/sys/class/drm/*`
        (measured_fps paths). Không dùng `sysfs` vì nó quá rộng và xung đột
        với neverallow `coredomain -sysfs:file no_rw_file_perms` trên các ROM mới.

    Vendor sepolicy: thêm `(allow priv_app_XX vendor_sysfs_graphics ...)` tương
    tự như `(allow system_app_XX vendor_sysfs_graphics ...)` đang có.
    """
    print("\n⚡ Đang patch SELinux policy cho real FPS (priv_app / vendor_sysfs_graphics)...")

    work = output_dir or project_manger.current_work_path()
    if not work or not os.path.isdir(work):
        print("[real_fps] ABORT: project folder not found")
        return

    plat_target_line = "(allow priv_app fuse_device (chr_file (read write)))"
    plat_insert_lines = [
        "(allow priv_app proc_stat (file (ioctl read getattr lock map open watch watch_reads)))",
        "(allow priv_app vendor_sysfs_graphics (dir (getattr open search)))",
        "(allow priv_app vendor_sysfs_graphics (file (getattr open read watch watch_reads)))",
        "(allow priv_app vendor_sysfs_graphics (lnk_file (getattr read)))",
    ]

    plat_path = _find_first_by_name(work, "plat_sepolicy.cil")
    if plat_path is None:
        print("    ❌ Không tìm thấy plat_sepolicy.cil trong output_dir")
    else:
        print(f"    🔍 Tìm thấy plat_sepolicy.cil -> {plat_path}")
        if _insert_lines_after(
            plat_path,
            plat_target_line,
            plat_insert_lines,
            guard_text="(allow priv_app vendor_sysfs_graphics (file",
        ):
            print("    ✅ Đã patch plat_sepolicy.cil (priv_app -> proc_stat/vendor_sysfs_graphics)")
            _normalize_unix_newlines(plat_path)

    vendor_path = _find_first_by_name(work, "vendor_sepolicy.cil")
    if vendor_path is None:
        print("    ❌ Không tìm thấy vendor_sepolicy.cil trong output_dir")
    else:
        print(f"    🔍 Tìm thấy vendor_sepolicy.cil -> {vendor_path}")
        with open(vendor_path, "r", encoding="utf-8") as f:
            content = f.read()
        # Lấy domain priv_app_* có trong file (vd: priv_app_33_0 hoặc priv_app_202504)
        priv_domains = re.findall(r"\bpriv_app_(\d+(?:_\d+)*)\b", content)
        if not priv_domains:
            print("    ❌ Không tìm thấy domain priv_app_* trong vendor_sepolicy.cil")
        else:
            # Lấy domain dài nhất (ưu tiên format mới như priv_app_202504)
            priv_app_ver = f"priv_app_{max(priv_domains, key=len)}"
            vendor_insert_lines = [
                f"(allow {priv_app_ver} vendor_sysfs_graphics (dir (open search)))",
                f"(allow {priv_app_ver} vendor_sysfs_graphics (file (read getattr open)))",
                f"(allow {priv_app_ver} vendor_sysfs_graphics (lnk_file (read getattr open)))",
            ]
            guard_text = f"(allow {priv_app_ver} vendor_sysfs_graphics (lnk_file"
            if guard_text in content:
                print(f"    ℹ️ Bỏ qua vendor_sepolicy.cil: guard đã tồn tại ('{guard_text}').")
            else:
                try:
                    if content and not content.endswith("\n"):
                        content += "\n"
                    content += "\n".join(vendor_insert_lines) + "\n"
                    with open(vendor_path, "w", encoding="utf-8", newline="\n") as f:
                        f.write(content)
                    print(f"    ✅ Đã patch vendor_sepolicy.cil ({priv_app_ver} -> vendor_sysfs_graphics, thêm vào cuối file)")
                    _normalize_unix_newlines(vendor_path)
                except Exception as exc:
                    print(f"    ❌ Lỗi khi ghi vendor_sepolicy.cil: {exc}")

    print("🏁 Hoàn tất real_fps()")


def disable_signature_verification_a15(work_dir, settings=None) -> None:
    """Disable Signature Verification for Android 15 (smali-only patches)."""
    _disable_signature_verification_common(work_dir, "A15")

def disable_signature_verification_a14(work_dir, settings=None) -> None:
    """Disable Signature Verification for Android 14 (smali-only patches)."""
    _disable_signature_verification_common(work_dir, "A15")


def _find_first_by_name(root, name):
    """Trả về Path đầu tiên có tên `name` (file hoặc folder) trong `root`, hoặc None."""
    if not root or not os.path.isdir(root):
        return None
    for dirpath, dirnames, filenames in os.walk(root):
        if name in filenames:
            return os.path.join(dirpath, name)
        if name in dirnames:
            return os.path.join(dirpath, name)
    return None


def _insert_lines_after(file_path, target_line, insert_lines, guard_text=""):
    """Chèn các dòng `insert_lines` ngay sau `target_line` trong `file_path`.

    Nếu `guard_text` đã tồn tại trong file thì bỏ qua (idempotent).
    Trả về True nếu đã chèn (hoặc đã có sẵn), False nếu lỗi/không tìm thấy.
    """
    if not os.path.isfile(file_path):
        print(f"    ⚠️ Không tìm thấy file: {file_path}")
        return False

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
        content_str = "".join(lines)

        if guard_text and guard_text in content_str:
            print(f"    ℹ️ Bỏ qua {os.path.basename(file_path)}: guard đã tồn tại ('{guard_text[:60]}').")
            return True

        target_idx = -1
        for idx, line in enumerate(lines):
            if target_line in line:
                target_idx = idx
                break

        if target_idx == -1:
            print(f"    ⚠️ Không tìm thấy dòng target trong {os.path.basename(file_path)}: {target_line[:80]}")
            return False

        indent = ""
        for ch in lines[target_idx]:
            if ch in (" ", "\t"):
                indent += ch
            else:
                break

        normalized_inserts = []
        for ins in insert_lines:
            if not ins.endswith("\n"):
                ins = ins + "\n"
            if indent and ins.strip() and not ins.startswith(indent) and not ins.startswith("\n"):
                ins = indent + ins.lstrip()
            normalized_inserts.append(ins)

        if lines[target_idx].endswith("\n"):
            insert_pos = target_idx + 1
        else:
            insert_pos = target_idx
            normalized_inserts = [lines[target_idx]] + normalized_inserts
            lines[target_idx] = ""

        lines[insert_pos:insert_pos] = normalized_inserts
        
        with open(file_path, "w", encoding="utf-8", errors="ignore") as f:
            f.writelines(lines)
        return True
    except Exception as exc:
        print(f"    ❌ Lỗi khi chèn dòng vào {os.path.basename(file_path)}: {exc}")
        return False


def _normalize_unix_newlines(file_path):
    """Chuyển tất cả line endings thành LF (Unix style)."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        content = content.replace("\r\n", "\n").replace("\r", "\n")
        with open(file_path, "w", encoding="utf-8", errors="ignore", newline="\n") as f:
            f.write(content)
    except Exception as exc:
        print(f"    ⚠️ Lỗi khi normalize newlines cho {os.path.basename(file_path)}: {exc}")

def configure_runtime(
    repo_root: str | None = None,
    work_path: str | None = None,
    setting_ini: str | None = None,
    settings_overrides: dict[str, str] | None = None,
) -> None:
    """Configure headless paths and settings before invoking mod handlers."""
    global cwd_path
    old_root = cwd_path
    if repo_root:
        new_root = os.path.abspath(repo_root)
        cwd_path = new_root
        if new_root != old_root:
            for gname, gval in list(globals().items()):
                if gname.startswith('DEFAULT_') and isinstance(gval, str) and gval.startswith(old_root):
                    rel = os.path.relpath(gval, old_root)
                    globals()[gname] = os.path.join(new_root, rel)
    if setting_ini and os.path.isfile(setting_ini):
        settings.load_ini(setting_ini)
    else:
        default_ini = os.path.join(cwd_path, 'bin', 'setting.ini')
        if os.path.isfile(default_ini):
            settings.load_ini(default_ini)
    if settings_overrides:
        for k, v in settings_overrides.items():
            settings.set_value(k, v)
    if work_path:
        project_manger.set_work_path(work_path)
