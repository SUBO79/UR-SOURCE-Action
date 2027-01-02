#!/usr/bin/env python3
"""Headless UR-SOURCE APK mods (MiuiSystemUI, Settings, PowerKeeper, Provision).

Extracted from UR-SOURCE/src/tkui/tool.py with fail-fast APKEditor checks,
staging cleanup, and zero tkinter / GUI dependencies.
"""

from __future__ import annotations

import base64
import glob
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

# <repo_root> = three levels above src/core/apk_mods.py
cwd_path = str(Path(__file__).resolve().parent.parent.parent)


# --- Notification & shared smali helpers from UR-SOURCE/src/tkui/tool.py ---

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

    # Dynamic scan for R8-obfuscated & newly added classes referencing IS_INTERNATIONAL_BUILD
    known_rel = {p.replace("\\", "/") for p in _UR_POWERKEEPER_CLASSES}
    extra_files = 0
    extra_lines = 0
    for dex_dir in dex_dirs:
        for dirpath, _dirnames, filenames in os.walk(dex_dir):
            for fname in filenames:
                if not fname.endswith(".smali"):
                    continue
                fpath = os.path.join(dirpath, fname)
                rel = os.path.relpath(fpath, dex_dir).replace("\\", "/")
                if rel in known_rel or rel == "miui/hyperur/Build.smali":
                    continue
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as fh:
                        original = fh.read()
                except OSError:
                    continue
                if "Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z" not in original:
                    continue
                updated, count = _UR_PATTERN_IS_INTL.subn(
                    r"\1\2, Lmiui/hyperur/Build;->IS_UR_BUILD:Z", original
                )
                if count > 0 and updated != original:
                    try:
                        with open(fpath, "w", encoding="utf-8", errors="ignore", newline="") as fh:
                            fh.write(updated)
                        extra_files += 1
                        extra_lines += count
                        print(f"[OK] {label} (dynamic): patched {rel} ({count} IS_INTERNATIONAL_BUILD)")
                    except OSError as exc:
                        print(f"[ERROR] {label} (dynamic): failed {rel}: {exc}")

    total_files += extra_files
    total_lines += extra_lines
    _ur_copy_build_smali(dex_dirs[0], label)

    print(
        f"\n[OK] Done. Files: {total_files} (dynamic: {extra_files}), "
        f"IS_INTERNATIONAL_BUILD refs: {total_lines}"
    )


# Relative class paths taken from patch_systemui in bin/patcher.sh
# Includes both OS2/OS3/OS4 paths and OS1 (Android 14) notification package paths.
_UR_SYSTEMUI_CLASSES = (
    "com/android/systemui/statusbar/notification/utils/NotificationUtil.smali",
    "com/android/systemui/statusbar/notification/NotificationUtil.smali",
    "com/android/systemui/MiuiOperatorCustomizedPolicy.smali",
    "com/miui/systemui/notification/MiuiBaseNotifUtil.smali",
    "com/miui/systemui/notification/NotificationSettingsManager.smali",
    "com/android/systemui/statusbar/notification/NotificationSettingsManager.smali",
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



# --- Build prop & smali lookup helpers ---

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


# --- MiuiSystemUI, Settings, PowerKeeper, Provision mod pipelines ---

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

    if is_a15:
        os_label = os_key or 'A15'
        if not redivision_ready or not os.path.isfile(redivision_dst):
            print(f"\n[ERROR] ROM là Android 15 ({os_label}) nhưng không tìm thấy {REDIVISION_JAR_NAME} tại {redivision_src}")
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
            print(f"\n[OK] Phát hiện ROM Android 15 ({os_label}), đang chạy {REDIVISION_JAR_NAME} {MIUI_SYSTEM_UI_APK_NAME} ...")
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


def _run_apkeditor_build_with_redivision(
    cmd: list[str],
    apk_name: str,
    apk_src_dir: str,
    output_apk: str,
    work_dir: str,
    redivision_limit: int = 55000,
) -> subprocess.CompletedProcess:
    """Run ``APKEditor.jar b`` and auto-recover from DEX 64K overflow via ``redivision.jar``.

    If smali fails with ``Unsigned short value out of range``, runs
    ``bin/redivision/redivision.jar <apk_src_dir> <limit>`` to rebalance
    ``smali/classes*``, deletes stale ``<apk_src_dir>/.cache`` so APKEditor
    recompiles every redistributed DEX, and retries ``cmd`` once.
    """
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=work_dir)
    if result.returncode == 0:
        return result

    combined_err = (result.stderr or "") + "\n" + (result.stdout or "")
    if "Unsigned short value out of range" not in combined_err:
        return result

    rediv_jar = os.path.join(work_dir, "redivision.jar")
    if not os.path.isfile(rediv_jar):
        rediv_jar = os.path.join(cwd_path, "bin", "redivision", "redivision.jar")
    if not os.path.isfile(rediv_jar):
        print(f"\n[WARN] Không tìm thấy redivision.jar để xử lý tràn DEX 65535 cho {apk_name}")
        return result

    print(
        f"\n[INFO] Phát hiện tràn giới hạn 65535 DEX khi build {apk_name}, "
        f"đang chạy redivision.jar (limit={redivision_limit}) trên {os.path.basename(apk_src_dir)} và build lại..."
    )
    rediv_res = subprocess.run(
        ["java", "-jar", rediv_jar, apk_src_dir, str(redivision_limit)],
        capture_output=True,
        text=True,
        cwd=work_dir,
    )
    if rediv_res.stdout and rediv_res.stdout.strip():
        print(rediv_res.stdout.strip())
    if rediv_res.returncode != 0:
        rerr = (rediv_res.stderr or rediv_res.stdout or "").strip()
        print(f"\n[WARN] redivision.jar trên {os.path.basename(apk_src_dir)} thất bại: {rerr}")
        return result

    cache_dir = os.path.join(apk_src_dir, ".cache")
    if os.path.isdir(cache_dir):
        shutil.rmtree(cache_dir, ignore_errors=True)
    if os.path.exists(output_apk):
        try:
            os.remove(output_apk)
        except OSError:
            pass
    return subprocess.run(cmd, capture_output=True, text=True, cwd=work_dir)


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
        result = _run_apkeditor_build_with_redivision(
            cmd, MIUI_SYSTEM_UI_APK_NAME, apk_src_dir, output_apk, output_dir
        )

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
    
    # Find MiuiBaseNotifUtil.smali (OS2/3/4) or fallback to NotificationUtil.smali (OS1/A14)
    miui_base_notif_util_file = _find_smali(apk_src_dir, "MiuiBaseNotifUtil.smali")
    if not miui_base_notif_util_file:
        miui_base_notif_util_file = _find_smali(apk_src_dir, "NotificationUtil.smali")
    if not miui_base_notif_util_file:
        print("\n[WARN] Không tìm thấy MiuiBaseNotifUtil.smali hoặc NotificationUtil.smali")
        miui_base_notif_ok = False
    else:
        # Patch shouldSuppressFold()Z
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
            print(f"\n[OK] Đã patch {os.path.basename(miui_base_notif_util_file)}: shouldSuppressFold()Z")
    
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
        result = _run_apkeditor_build_with_redivision(
            cmd, POWERKEEPER_APK_NAME, apk_src_dir, output_apk, work_dir
        )
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            print(f"\n[ERROR] Lỗi khi build lại {POWERKEEPER_APK_NAME}: {err or f'exit code {result.returncode}'}")
            return False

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

    # === Patch DisplayFrameSetting setScreenEffect* methods to short-circuit when ForceMaxFps is on ===
    display_setting_file = _find_smali(apk_src_dir, "DisplayFrameSetting.smali")
    if display_setting_file is None:
        print(f"\n[WARN] Không tìm thấy DisplayFrameSetting.smali trong {apk_src_dir} - bỏ qua patch setScreenEffect")
    else:
        _patch_display_frame_setting_set_screen_effect(display_setting_file)

    # === Patch ThermalManager (dialog thresholds + getDisplayCtrlCode) while ForceMaxFps is on ===
    thermal_manager_file = _find_smali(apk_src_dir, "ThermalManager.smali")
    if thermal_manager_file is None:
        print(f"\n[WARN] Không tìm thấy ThermalManager.smali trong {apk_src_dir} - bỏ qua patch thermal threshold")
    else:
        _patch_thermal_manager_dialog_threshold(thermal_manager_file)
        _patch_thermal_manager_display_ctrl_code(thermal_manager_file)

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
    """Patch ``setScreenEffect*`` methods in ``DisplayFrameSetting.smali``.

    Inserts an early-return guard at the top of each matching method
    (right after ``.locals`` / ``.registers``) whenever
    ``ForceMaxFps.isForceMaxFps(mContext)`` returns true:

    - ``setScreenEffect(II)V``
    - ``setScreenEffect(Ljava/lang/String;II)V``
    - ``setScreenEffectInternal(IILjava/lang/String;)V``

    Uses ``move-object/from16 v0, p0`` before ``iget-object`` so methods with
    ``>= 16`` locals (such as ``setScreenEffect(Ljava/lang/String;II)V`` where
    ``p0`` is ``v16``) assemble cleanly without exceeding 4-bit register limits.
    Idempotent per method.
    """
    import re as _re

    end_method_pattern = _re.compile(r"^\s*\.end\s+method", _re.MULTILINE)
    locals_pattern = _re.compile(r"^([ \t]*)\.(locals|registers)[ \t]+(\d+)", _re.MULTILINE)

    method_specs = (
        {
            "name": "setScreenEffect(II)V",
            "pattern": _re.compile(r"\.method[^\n()]*\bsetScreenEffect\(II\)V\b", _re.MULTILINE),
            "marker": "force_max_fps_patched_v2",
            "label": "cond_fmf_orig",
            "param_regs": 3,  # p0, p1, p2
        },
        {
            "name": "setScreenEffect(Ljava/lang/String;II)V",
            "pattern": _re.compile(
                r"\.method[^\n()]*\bsetScreenEffect\(Ljava/lang/String;II\)V\b",
                _re.MULTILINE,
            ),
            "marker": "force_max_fps_str_patched_v1",
            "label": "cond_fmf_str_orig",
            "param_regs": 4,  # p0, p1, p2, p3
        },
        {
            "name": "setScreenEffectInternal(IILjava/lang/String;)V",
            "pattern": _re.compile(
                r"\.method[^\n()]*\bsetScreenEffectInternal\(IILjava/lang/String;\)V\b",
                _re.MULTILINE,
            ),
            "marker": "force_max_fps_internal_patched_v1",
            "label": "cond_fmf_internal_orig",
            "param_regs": 4,  # p0, p1, p2, p3
        },
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    base_name = os.path.basename(file_path)
    if "mContext:Landroid/content/Context;" not in content:
        print(f"\n[WARN] Không tìm thấy field mContext trong {base_name} - bỏ qua patch setScreenEffect")
        return False

    changed = False
    ok_count = 0

    for spec in method_specs:
        method_match = spec["pattern"].search(content)
        if method_match is None:
            print(f"\n[WARN] Không tìm thấy method {spec['name']} trong {base_name}")
            continue

        method_start = method_match.end()
        end_match = end_method_pattern.search(content, method_start)
        if end_match is None:
            print(f"\n[WARN] Không tìm thấy .end method sau {spec['name']} trong {base_name}")
            continue

        method_end = end_match.start()
        method_body = content[method_start:method_end]

        if spec["marker"] in method_body or "ForceMaxFps;->isForceMaxFps" in method_body:
            print(f"\n[OK] Bỏ qua {base_name}: {spec['name']} đã được patch trước đó")
            ok_count += 1
            continue

        dir_match = locals_pattern.search(method_body)
        if dir_match is None:
            print(f"\n[WARN] Không tìm thấy .locals/.registers trong {spec['name']} của {base_name}")
            continue

        indent, kind, count = dir_match.group(1), dir_match.group(2), int(dir_match.group(3))
        min_count = 1 if kind == "locals" else (1 + spec["param_regs"])
        new_dir = f"{indent}.{kind} {max(count, min_count)}"
        label = spec["label"]
        insert_block = (
            "\n"
            f"    # {spec['marker']}\n"
            "    move-object/from16 v0, p0\n"
            "\n"
            "    iget-object v0, v0, Lcom/miui/powerkeeper/statemachine/DisplayFrameSetting;->mContext:Landroid/content/Context;\n"
            "\n"
            "    invoke-static {v0}, Lcom/miui/powerkeeper/utils/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z\n"
            "\n"
            "    move-result v0\n"
            "\n"
            f"    if-eqz v0, :{label}\n"
            "\n"
            "    return-void\n"
            "\n"
            f"    :{label}\n"
        )
        final_body = (
            method_body[:dir_match.start()]
            + new_dir
            + "\n"
            + insert_block
            + method_body[dir_match.end():]
        )

        content = content[:method_start] + final_body + content[method_end:]
        changed = True
        ok_count += 1
        print(f"\n[OK] Đã patch {spec['name']} trong {base_name}")

    if not changed:
        return ok_count > 0

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore") as fh:
            fh.write(content)
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False


def _patch_thermal_manager_display_ctrl_code(file_path: str) -> bool:
    """Patch ``ThermalManager.getDisplayCtrlCode()I`` to return ``0`` when ForceMaxFps is on.

    Prevents thermal control from dropping display refresh rate to 60Hz when the
    device heats up while ``force_max_fps`` is enabled. Falls through to the
    original implementation when ``force_max_fps`` is disabled. Idempotent.
    """
    import re as _re

    method_pattern = _re.compile(r"\.method[^\n()]*\bgetDisplayCtrlCode\(\)I\b", _re.MULTILINE)
    end_method_pattern = _re.compile(r"^\s*\.end\s+method", _re.MULTILINE)
    locals_pattern = _re.compile(r"^([ \t]*)\.(locals|registers)[ \t]+(\d+)", _re.MULTILINE)
    patch_marker = "force_max_fps_display_ctrl_patched_v1"

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi đọc {file_path}: {exc}")
        return False

    base_name = os.path.basename(file_path)
    if "mContext:Landroid/content/Context;" not in content:
        print(f"\n[WARN] Không tìm thấy field mContext trong {base_name} - bỏ qua patch getDisplayCtrlCode")
        return False

    method_match = method_pattern.search(content)
    if method_match is None:
        print(f"\n[WARN] Không tìm thấy method getDisplayCtrlCode()I trong {base_name}")
        return False

    method_start = method_match.end()
    end_match = end_method_pattern.search(content, method_start)
    if end_match is None:
        print(f"\n[WARN] Không tìm thấy .end method sau getDisplayCtrlCode()I trong {base_name}")
        return False

    method_end = end_match.start()
    method_body = content[method_start:method_end]

    if patch_marker in method_body or "ForceMaxFps;->isForceMaxFps" in method_body:
        print(f"\n[OK] Bỏ qua {base_name}: getDisplayCtrlCode()I đã được patch trước đó")
        return True

    dir_match = locals_pattern.search(method_body)
    if dir_match is None:
        print(f"\n[WARN] Không tìm thấy .locals/.registers trong getDisplayCtrlCode()I của {base_name}")
        return False

    indent, kind, count = dir_match.group(1), dir_match.group(2), int(dir_match.group(3))
    min_count = 1 if kind == "locals" else 2
    new_dir = f"{indent}.{kind} {max(count, min_count)}"
    insert_block = (
        "\n"
        f"    # {patch_marker}\n"
        "    move-object/from16 v0, p0\n"
        "\n"
        "    iget-object v0, v0, Lcom/miui/powerkeeper/feedbackcontrol/ThermalManager;->mContext:Landroid/content/Context;\n"
        "\n"
        "    invoke-static {v0}, Lcom/miui/powerkeeper/utils/ForceMaxFps;->isForceMaxFps(Landroid/content/Context;)Z\n"
        "\n"
        "    move-result v0\n"
        "\n"
        "    if-eqz v0, :cond_fmf_disp_ctrl_orig\n"
        "\n"
        "    const/4 v0, 0x0\n"
        "\n"
        "    return v0\n"
        "\n"
        "    :cond_fmf_disp_ctrl_orig\n"
    )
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
        print(f"\n[OK] Đã patch getDisplayCtrlCode()I trong {base_name}")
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
    
    # Find APKEditor.jar - check work_dir first, then cwd_path/bin/apktool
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
        result = _run_apkeditor_build_with_redivision(
            cmd, SETTINGS_APK_NAME, apk_src_dir, output_apk, work_dir
        )
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            print(f"\n[ERROR] Lỗi khi build lại {SETTINGS_APK_NAME}: {err or f'exit code {result.returncode}'}")
            return False
        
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

    field_match = _re.search(
        r"^[ \t]*\.field[ \t]+private[ \t]+static[ \t]+\w+:Landroid/content/Context;[ \t]*$",
        content,
        _re.MULTILINE,
    )
    if field_match is None:
        print(
            f"\n[WARN] Không tìm thấy '.field private static <name>:Landroid/content/Context;' trong "
            f"{os.path.basename(file_path)} - bỏ qua patch zkContext"
        )
        return False

    matched_line = field_match.group(0)
    new_content = (
        content[: field_match.end()]
        + f"\n{new_field}"
        + content[field_match.end() :]
    )

    try:
        with open(file_path, "w", encoding="utf-8", errors="ignore", newline="\n") as fh:
            fh.write(new_content)
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi ghi {file_path}: {exc}")
        return False

    print(
        f"\n[OK] Đã thêm '{new_field}' dưới '{matched_line.strip()}' trong "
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
    # Supports both Landroid/app/Application; (A15/A16/A17) and Lmiuix/app/Application; (A14/OS1).
    super_pattern = _re.compile(
        r"^[ \t]*invoke-super \{p0\}, L(?:android/app|miuix/app)/Application;->onCreate\(\)V[ \t]*$",
        _re.MULTILINE,
    )
    super_match = super_pattern.search(method_body)
    if super_match is None:
        print(
            f"\n[WARN] Không tìm thấy dòng '{super_invoke}' (hoặc Lmiuix/app/Application;) trong onCreate()V của "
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


def _patch_miui_version_card_layout(target_file: str) -> bool:
    """Resize @id/miui_logo_view to 300dp x 300dp in-place without overwriting
    the ROM's native update-button layout (OS1 A14 uses RelativeLayout +
    Widget.Button.Primary, whereas OS2/OS3/OS4 use HyperCardView +
    MyCardView.Border).
    """
    with open(target_file, "r", encoding="utf-8") as f:
        content = f.read()

    def _update_imageview(match: re.Match) -> str:
        tag = match.group(0)
        tag = re.sub(
            r'\bandroid:layout_width="[^"]*"',
            'android:layout_width="300dp"',
            tag,
            count=1,
        )
        tag = re.sub(
            r'\bandroid:layout_height="[^"]*"',
            'android:layout_height="300dp"',
            tag,
            count=1,
        )
        tag = re.sub(
            r'\r?\n[ \t]*android:layout_marginTop="[^"]*"(?=[ \t]*(?:\r?\n|/>))',
            "",
            tag,
        )
        tag = re.sub(r'[ \t]+android:layout_marginTop="[^"]*"', "", tag)
        return tag

    new_content, count = re.subn(
        r'<ImageView\b[^>]*\bandroid:id="@\+?id/miui_logo_view"[^>]*/>',
        _update_imageview,
        content,
        count=1,
        flags=re.DOTALL,
    )
    if count == 0:
        return False
    if new_content != content:
        with open(target_file, "w", encoding="utf-8", newline="") as f:
            f.write(new_content)
    return True


def _handle_replace_logo_hyperur(work_dir: str, settings) -> None:
    """Replace logo files from bin/logo into Settings_apk_src.
    
    This handler copies logo drawables from bin/logo into Settings APK source
    and patches ``layout/miui_version_card.xml`` in-place so the HyperUR logo
    size (300dp x 300dp) is applied without clobbering OS-specific layout
    resources (e.g., OS1 Android 14 lacks HyperCardView / @style/MyCardView.Border):
        - drawable/        -> <settings_src>/resources/package_1/res/drawable/
        - drawable-night/  -> <settings_src>/resources/package_1/res/drawable-night/
        - layout/          -> in-place patch of @id/miui_logo_view in miui_version_card.xml
    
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
                
                norm_rel = rel_path.replace("\\", "/")
                if norm_rel == "layout/miui_version_card.xml":
                    try:
                        if _patch_miui_version_card_layout(target_file):
                            replaced_count += 1
                            print(f"\n[OK] Đã patch in-place {rel_path} (@id/miui_logo_view -> 300dp) -> {target_file}")
                        else:
                            print(f"\n[WARN] Không tìm thấy @id/miui_logo_view trong {target_file}, bỏ qua để tránh lỗi tài nguyên")
                            skipped_count += 1
                    except Exception as exc:
                        print(f"\n[ERROR] Lỗi khi patch {rel_path} -> {target_file}: {exc}")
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
            '  <com.android.settings.device.UrHeroBgView\n'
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


def _resolve_settings_glass_bundle() -> str | None:
    """Locate ``bin/settings_glass`` across known project root candidates."""
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], "bin", "settings_glass"))
    _here = os.path.abspath(__file__)
    base = os.path.dirname(_here)
    for _ in range(3):
        candidates.append(os.path.join(base, "bin", "settings_glass"))
        base = os.path.dirname(base)
    return next((p for p in candidates if os.path.isdir(p)), None)


def _handle_settings_glass(work_dir: str, settings) -> None:
    """Install Settings Frosted Glass & Transparency mod (A15/A16/A17 compatible).

    Stages ``com/android/settings/SettingsGlassHelper{,$1,$2}.smali`` into the
    highest ``smali/classes*`` dex directory and hooks:
      1. ``SettingsApplication.onCreate()V`` -> ``SettingsGlassHelper.init(this)``
      2. ``PreferenceFragment.{setWindowBackground|setActionBarOverLayoutBg}()V``
         -> delegate to ``SettingsGlassHelper.applyToActivity(activity)`` when enabled
      3. ``PreferenceFragment$FrameDecoration`` & ``CardItemDecoration``
         -> pass card group color through ``SettingsGlassHelper.adjustCardColor(I)I``

    Controlled at runtime by ``Settings.System`` keys written by UR Manager:
      - ``hyperur_settings_glass_enabled`` (0 = stock opaque, 1 = frosted glass)
      - ``hyperur_settings_glass_transparency`` (0..100, default 35)
    """
    import re as _re

    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    print("\n[INFO] Đang cài đặt nền kính mờ & độ trong suốt cho Settings...")

    bundle_root = _resolve_settings_glass_bundle()
    if bundle_root is None:
        print("\n[ERROR] Không tìm thấy thư mục bin/settings_glass - hủy patch")
        return

    src_smali_dir = os.path.join(bundle_root, "smali", "com", "android", "settings")
    helper_files = (
        "SettingsGlassHelper.smali",
        "SettingsGlassHelper$1.smali",
        "SettingsGlassHelper$2.smali",
    )
    if not all(os.path.isfile(os.path.join(src_smali_dir, fn)) for fn in helper_files):
        print("\n[ERROR] Thiếu file SettingsGlassHelper*.smali trong bin/settings_glass - hủy patch")
        return

    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    smali_root = os.path.join(settings_src_dir, "smali")
    if not os.path.isdir(settings_src_dir) or not os.path.isdir(smali_root):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return

    # 1. Remove stale SettingsGlassHelper*.smali across all dex dirs and copy into highest classes*
    dex_dirs = []
    for entry in os.listdir(smali_root):
        full = os.path.join(smali_root, entry)
        if not os.path.isdir(full) or not entry.startswith("classes"):
            continue
        pkg_dir = os.path.join(full, "com", "android", "settings")
        if os.path.isdir(pkg_dir):
            for fn in helper_files:
                stale = os.path.join(pkg_dir, fn)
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
    target_pkg_dir = os.path.join(target_dex_root, "com", "android", "settings")
    os.makedirs(target_pkg_dir, exist_ok=True)
    for fn in helper_files:
        shutil.copy2(os.path.join(src_smali_dir, fn), os.path.join(target_pkg_dir, fn))
    print(f"\n[OK] Đã chép {len(helper_files)} file SettingsGlassHelper*.smali -> {target_dex_name}")

    def _find_rel_smali(rel_posix: str) -> str | None:
        rel_parts = rel_posix.split("/")
        for _, _, dex_root in dex_dirs:
            cand = os.path.join(dex_root, *rel_parts)
            if os.path.isfile(cand):
                return cand
        return None

    # 2. Hook SettingsApplication.onCreate()V
    app_path = _find_rel_smali("com/android/settings/SettingsApplication.smali")
    if app_path:
        with open(app_path, "r", encoding="utf-8", errors="ignore") as fh:
            app_txt = fh.read()
        if "Lcom/android/settings/SettingsGlassHelper;->init(" in app_txt:
            print("\n[SKIP] SettingsApplication.smali đã được patch settings_glass trước đó")
        else:
            def _patch_app_oncreate(m: _re.Match) -> str:
                body = m.group(2)
                new_body, cnt = _re.subn(
                    r"(invoke-super\s+\{p0\},\s+L[^\s;]+;->onCreate\(\)V)",
                    r"\1\n\n    invoke-static {p0}, Lcom/android/settings/SettingsGlassHelper;->init(Landroid/app/Application;)V",
                    body,
                    count=1,
                )
                return m.group(1) + (new_body if cnt else body) + m.group(3)

            new_app, app_cnt = _re.subn(
                r"(\.method\s+public\s+onCreate\(\)V[^\n]*\r?\n)(.*?)(\.end method)",
                _patch_app_oncreate,
                app_txt,
                count=1,
                flags=_re.DOTALL,
            )
            if app_cnt and new_app != app_txt:
                with open(app_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new_app)
                print("\n[OK] Đã hook SettingsApplication.onCreate() -> SettingsGlassHelper.init()")
            else:
                print("\n[WARN] Không tìm thấy invoke-super onCreate() trong SettingsApplication.smali")
    else:
        print("\n[WARN] Không tìm thấy SettingsApplication.smali")

    # 3. Hook PreferenceFragment.{setWindowBackground|setActionBarOverLayoutBg}()V
    pf_path = _find_rel_smali("miuix/preference/PreferenceFragment.smali")
    if pf_path:
        with open(pf_path, "r", encoding="utf-8", errors="ignore") as fh:
            pf_txt = fh.read()
        if "Lcom/android/settings/SettingsGlassHelper;->isEnabled()Z" in pf_txt:
            print("\n[SKIP] PreferenceFragment.smali đã được patch settings_glass trước đó")
        else:
            pf_patched = False

            def _patch_pf_bg(m: _re.Match) -> str:
                nonlocal pf_patched
                body = m.group(2)
                guard_pat = _re.compile(
                    r"(invoke-virtual\s+\{(v\d+)\},\s+Landroid/app/Activity;->getWindow\(\)Landroid/view/Window;\s+move-result-object\s+(v\d+))"
                )
                m_gw = guard_pat.search(body)
                if m_gw is None:
                    return m.group(0)
                act_reg = m_gw.group(2)
                tmp_reg = m_gw.group(3)
                injection = (
                    "invoke-static {}, Lcom/android/settings/SettingsGlassHelper;->isEnabled()Z\n\n"
                    f"    move-result {tmp_reg}\n\n"
                    f"    if-eqz {tmp_reg}, :cond_ur_glass_off\n\n"
                    f"    invoke-static {{{act_reg}}}, Lcom/android/settings/SettingsGlassHelper;->applyToActivity(Landroid/app/Activity;)V\n\n"
                    "    return-void\n\n"
                    "    :cond_ur_glass_off\n    "
                )
                new_body = body[:m_gw.start()] + injection + body[m_gw.start():]
                pf_patched = True
                return m.group(1) + new_body + m.group(3)

            new_pf = _re.sub(
                r"(\.method\s+private\s+(?:setWindowBackground|setActionBarOverLayoutBg)\(\)V[^\n]*\r?\n)(.*?)(\.end method)",
                _patch_pf_bg,
                pf_txt,
                count=1,
                flags=_re.DOTALL,
            )
            if pf_patched and new_pf != pf_txt:
                with open(pf_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new_pf)
                print("\n[OK] Đã hook PreferenceFragment background guard -> SettingsGlassHelper")
            else:
                print("\n[WARN] Không tìm thấy setWindowBackground/setActionBarOverLayoutBg trong PreferenceFragment.smali")
    else:
        print("\n[WARN] Không tìm thấy miuix/preference/PreferenceFragment.smali")

    # 4. Hook PreferenceFragment$FrameDecoration card group color
    fd_path = _find_rel_smali("miuix/preference/PreferenceFragment$FrameDecoration.smali")
    if fd_path:
        with open(fd_path, "r", encoding="utf-8", errors="ignore") as fh:
            fd_txt = fh.read()
        if "Lcom/android/settings/SettingsGlassHelper;->adjustCardColor(I)I" in fd_txt:
            print("\n[SKIP] PreferenceFragment$FrameDecoration.smali đã được patch settings_glass trước đó")
        else:
            new_fd, cd_cnt = _re.subn(
                r"(invoke-virtual\s+\{v\d+\},\s+Landroid/graphics/drawable/ColorDrawable;->getColor\(\)I\s+move-result\s+(v\d+))"
                r"(\s+invoke-virtual\s+\{v\d+,\s+\2\},\s+Landroid/graphics/Paint;->setColor\(I\)V)",
                r"\1\n\n    invoke-static {\2}, Lcom/android/settings/SettingsGlassHelper;->adjustCardColor(I)I\n\n    move-result \2\3",
                fd_txt,
            )
            new_fd, chk_cnt = _re.subn(
                r"(mCheckableFilterColorNormal:I[\s\S]{0,160}?)"
                r"(\s+invoke-virtual\s+\{v\d+,\s+(v\d+)\},\s+Landroid/graphics/Paint;->setColor\(I\)V)",
                r"\1\n\n    invoke-static {\3}, Lcom/android/settings/SettingsGlassHelper;->adjustCardColor(I)I\n\n    move-result \3\2",
                new_fd,
                count=1,
            )
            if (cd_cnt + chk_cnt) > 0 and new_fd != fd_txt:
                with open(fd_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new_fd)
                print(f"\n[OK] Đã hook PreferenceFragment$FrameDecoration (card={cd_cnt}, checkable={chk_cnt})")
            else:
                print("\n[WARN] Không tìm thấy vị trí vẽ màu card trong PreferenceFragment$FrameDecoration.smali")
    else:
        print("\n[WARN] Không tìm thấy miuix/preference/PreferenceFragment$FrameDecoration.smali")

    # 5. Hook CardItemDecoration card group color
    ci_path = _find_rel_smali("miuix/recyclerview/card/CardItemDecoration.smali")
    if ci_path:
        with open(ci_path, "r", encoding="utf-8", errors="ignore") as fh:
            ci_txt = fh.read()
        if "Lcom/android/settings/SettingsGlassHelper;->adjustCardColor(I)I" in ci_txt:
            print("\n[SKIP] CardItemDecoration.smali đã được patch settings_glass trước đó")
        else:
            new_ci, ci_cnt = _re.subn(
                r"(invoke-virtual\s+\{v\d+\},\s+Landroid/graphics/drawable/ColorDrawable;->getColor\(\)I\s+move-result\s+(v\d+))"
                r"(\s+invoke-virtual\s+\{v\d+,\s+\2\},\s+Landroid/graphics/Paint;->setColor\(I\)V)",
                r"\1\n\n    invoke-static {\2}, Lcom/android/settings/SettingsGlassHelper;->adjustCardColor(I)I\n\n    move-result \2\3",
                ci_txt,
            )
            if ci_cnt > 0 and new_ci != ci_txt:
                with open(ci_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new_ci)
                print(f"\n[OK] Đã hook CardItemDecoration (card={ci_cnt})")
            else:
                print("\n[WARN] Không tìm thấy vị trí vẽ màu card trong CardItemDecoration.smali")
    else:
        print("\n[WARN] Không tìm thấy miuix/recyclerview/card/CardItemDecoration.smali")


def _resolve_dual_signal_bundle() -> str | None:
    """Locate ``bin/dual_signal`` across known project root candidates."""
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], "bin", "dual_signal"))
    _here = os.path.abspath(__file__)
    base = os.path.dirname(_here)
    for _ in range(3):
        candidates.append(os.path.join(base, "bin", "dual_signal"))
        base = os.path.dirname(base)
    return next((p for p in candidates if os.path.isdir(p)), None)


def _handle_dual_signal(work_dir: str, settings) -> None:
    """Install HyperOS Dual SIM Signal (2-row signal bars) into MiuiSystemUI_apk_src.

    Applies the 7 DEX hooks from ``bin/dual_signal/patch.py`` and stages
    ``com/mod/dualsignal/*.smali`` into a dedicated ``smali/classes<N+1>`` dex dir.
    Controlled at runtime by ``Settings.System.dual_signal_enable`` (default 1).
    Safely skips older/unsupported SystemUI layouts (e.g. OS1 A14 / OS2 A15) without
    mutating any files.
    """
    import importlib.util

    SYSUI_SRC_DIR_NAME = "MiuiSystemUI_apk_src"
    print("\n[INFO] Đang cài đặt DualSignal (2 hàng cột sóng SIM) cho MiuiSystemUI...")

    bundle_root = _resolve_dual_signal_bundle()
    if bundle_root is None:
        print("\n[ERROR] Không tìm thấy thư mục bin/dual_signal - hủy patch")
        return

    patch_script = os.path.join(bundle_root, "patch.py")
    payload_dir = os.path.join(bundle_root, "smali")
    if not os.path.isfile(patch_script) or not os.path.isdir(payload_dir):
        print("\n[ERROR] Thiếu patch.py hoặc smali trong bin/dual_signal - hủy patch")
        return

    sysui_src_dir = os.path.join(work_dir, SYSUI_SRC_DIR_NAME)
    if not os.path.isdir(sysui_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {sysui_src_dir}. Hãy chạy export + decompile trước")
        return

    spec = importlib.util.spec_from_file_location("_ur_dual_signal_patch", patch_script)
    if spec is None or spec.loader is None:
        print(f"\n[ERROR] Không thể nạp {patch_script}")
        return
    ds_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds_mod)

    try:
        res = ds_mod.patch(Path(sysui_src_dir), Path(payload_dir))
        print(
            f"\n[OK] DualSignal hoàn tất: files={res.get('files', 0)}, "
            f"hooks={res.get('hooks', 0)}, payload_root={res.get('payload_root', '')}"
        )
    except ds_mod.UnsupportedLayout as exc:
        print(f"\n[SKIP] DualSignal không hỗ trợ layout SystemUI bản ROM này ({exc})")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi cài DualSignal: {exc}")


def _resolve_cc_header_info_bundle() -> str | None:
    """Locate ``bin/cc_header_info`` across known project root candidates."""
    candidates = []
    if "cwd_path" in globals() and globals().get("cwd_path"):
        candidates.append(os.path.join(globals()["cwd_path"], "bin", "cc_header_info"))
    _here = os.path.abspath(__file__)
    base = os.path.dirname(_here)
    for _ in range(3):
        candidates.append(os.path.join(base, "bin", "cc_header_info"))
        base = os.path.dirname(base)
    return next((p for p in candidates if os.path.isdir(p)), None)


def _find_smali_file(smali_root: str, rel_subpath: str) -> str | None:
    """Locate ``<rel_subpath>`` inside any ``smali/classes*`` directory."""
    if not os.path.isdir(smali_root):
        return None
    for entry in sorted(os.listdir(smali_root)):
        cand = os.path.join(smali_root, entry, rel_subpath)
        if os.path.isfile(cand):
            return cand
    return None


def _pick_cc_header_info_dex_dir(smali_root: str) -> str:
    """Select an isolated or lightly populated dex dir for helper smali files."""
    existing: list[tuple[int, str]] = []
    for entry in os.listdir(smali_root):
        full = os.path.join(smali_root, entry)
        if not os.path.isdir(full):
            continue
        if entry == "classes":
            existing.append((1, entry))
        elif entry.startswith("classes") and entry[7:].isdigit():
            existing.append((int(entry[7:]), entry))
    if not existing:
        return os.path.join(smali_root, "classes")
    existing.sort()
    max_num, max_name = existing[-1]
    max_dir = os.path.join(smali_root, max_name)
    # Reuse the highest dex dir if it's a small extension dex (e.g. classes4 from dual_signal)
    if max_num >= 4:
        file_count = sum(len(fs) for _, _, fs in os.walk(max_dir))
        if file_count < 200:
            return max_dir
    return os.path.join(smali_root, f"classes{max_num + 1}")


def _handle_cc_header_info(work_dir: str, settings) -> None:
    """Install Control Center top-left header telemetry & signature into MiuiSystemUI_apk_src.

    Displays customizable signature (``Settings.System.hyperur_cc_header_signature``,
    defaults to ``HyperUR``) and live device temperature (°C), charging wattage (W),
    and available RAM (GB), synced with HyperOS Folme open/close animations and vertical
    expansion translation across Android 15, 16, and 17.
    Controlled at runtime by ``Settings.System.hyperur_cc_header_info_enabled`` (default 1).
    Safely skips unsupported older layouts (e.g. Android 14 OS1) without mutating files.
    """
    SYSUI_SRC_DIR_NAME = "MiuiSystemUI_apk_src"
    HELPER_DESC = "Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;"
    SHADE_REL = os.path.join("com", "android", "systemui", "controlcenter", "shade")

    print("\n[INFO] Đang cài đặt Control Center Header Info (chữ ký, °C, W, RAM) cho MiuiSystemUI...")

    bundle_root = _resolve_cc_header_info_bundle()
    if bundle_root is None:
        print("\n[ERROR] Không tìm thấy thư mục bin/cc_header_info - hủy patch")
        return

    payload_dir = os.path.join(bundle_root, "smali", SHADE_REL)
    helper_files = (
        "ControlCenterHeaderInfoHelper.smali",
        "ControlCenterHeaderInfoHelper$RefreshRunnable.smali",
    )
    if not all(os.path.isfile(os.path.join(payload_dir, fn)) for fn in helper_files):
        print("\n[ERROR] Thiếu file smali trong bin/cc_header_info - hủy patch")
        return

    sysui_src_dir = os.path.join(work_dir, SYSUI_SRC_DIR_NAME)
    smali_root = os.path.join(sysui_src_dir, "smali")
    if not os.path.isdir(smali_root):
        print(f"\n[ERROR] Không tìm thấy thư mục source {smali_root}. Hãy chạy export + decompile trước")
        return

    header_ctrl_path = _find_smali_file(smali_root, os.path.join(SHADE_REL, "ControlCenterHeaderController.smali"))
    header_view_path = _find_smali_file(smali_root, os.path.join(SHADE_REL, "ControlCenterHeaderView.smali"))
    expand_cb_path = _find_smali_file(
        smali_root,
        os.path.join(SHADE_REL, "ControlCenterHeaderExpandController$controlCenterCallback$1.smali"),
    )
    alpha_flow_path = _find_smali_file(
        smali_root,
        os.path.join(SHADE_REL, "CombinedHeaderController$start$2$1$1.smali"),
    )

    if not header_ctrl_path or not header_view_path or not expand_cb_path:
        print("\n[SKIP] Control Center Header Info không hỗ trợ layout SystemUI bản ROM này (thiếu ControlCenterHeaderController/ExpandController)")
        return

    # Validate required anchor methods before mutating any files
    with open(header_ctrl_path, "r", encoding="utf-8") as f:
        ctrl_src = f.read()
    with open(header_view_path, "r", encoding="utf-8") as f:
        view_src = f.read()
    with open(expand_cb_path, "r", encoding="utf-8") as f:
        cb_src = f.read()
    alpha_src = ""
    if alpha_flow_path:
        with open(alpha_flow_path, "r", encoding="utf-8") as f:
            alpha_src = f.read()

    if ".method public final updateConstraint()V" not in ctrl_src or ".method public final onAppearanceChanged(ZZ)V" not in cb_src:
        print("\n[SKIP] Control Center Header Info không khớp chữ ký phương thức trên bản ROM này")
        return

    # 1. Stage universal helper smali files into a clean dex dir
    target_dex_dir = _pick_cc_header_info_dex_dir(smali_root)
    target_pkg_dir = os.path.join(target_dex_dir, SHADE_REL)
    os.makedirs(target_pkg_dir, exist_ok=True)
    for fn in helper_files:
        shutil.copy2(os.path.join(payload_dir, fn), os.path.join(target_pkg_dir, fn))
    print(f"[OK] Đã chép {len(helper_files)} file ControlCenterHeaderInfoHelper*.smali -> {os.path.basename(target_dex_dir)}")

    hooks_applied = 0

    # 2. Patch ControlCenterHeaderController.smali (updateConstraint + updateControlViewAlpha)
    def _patch_method(src: str, method_sig: str, fn) -> tuple[str, int]:
        m = re.search(
            r"(\.method[^\n]*" + re.escape(method_sig) + r"\b[\s\S]*?\.end method)",
            src,
        )
        if not m:
            return src, 0
        body = m.group(1)
        new_body, count = fn(body)
        if count > 0 and new_body != body:
            return src[:m.start(1)] + new_body + src[m.end(1):], count
        return src, 0

    ctrl_changed = False
    if f"{HELPER_DESC}->configureConstraintSet(" not in ctrl_src:
        def _hook_update_constraint(body: str) -> tuple[str, int]:
            pat = re.compile(
                r"(^[ \t]*invoke-virtual \{(v\d+|p\d+), (v\d+|p\d+)\}, "
                r"Landroidx/constraintlayout/widget/ConstraintSet;->applyTo"
                r"\(Landroidx/constraintlayout/widget/ConstraintLayout;\)V)",
                re.MULTILINE,
            )
            def _repl(m: re.Match) -> str:
                cs_reg, cl_reg = m.group(2), m.group(3)
                return (
                    f"    invoke-static {{{cl_reg}, {cs_reg}}}, "
                    f"{HELPER_DESC}->configureConstraintSet"
                    f"(Landroidx/constraintlayout/widget/ConstraintLayout;"
                    f"Landroidx/constraintlayout/widget/ConstraintSet;)V\n\n"
                    f"{m.group(1)}"
                )
            return pat.subn(_repl, body)

        ctrl_src, n_cs = _patch_method(ctrl_src, "updateConstraint()V", _hook_update_constraint)
        if n_cs > 0:
            ctrl_changed = True
            hooks_applied += n_cs

    if f"{HELPER_DESC}->syncAlphaFromChild(" not in ctrl_src:
        def _hook_update_alpha(body: str) -> tuple[str, int]:
            pat = re.compile(
                r"(^[ \t]*invoke-virtual \{(v\d+|p\d+), (v\d+|p\d+)\}, "
                r"Landroid/widget/TextView;->setAlpha\(F\)V)",
                re.MULTILINE,
            )
            def _repl(m: re.Match) -> str:
                tv_reg, alpha_reg = m.group(2), m.group(3)
                return (
                    f"{m.group(1)}\n\n"
                    f"    invoke-static {{{tv_reg}, {alpha_reg}}}, "
                    f"{HELPER_DESC}->syncAlphaFromChild(Landroid/view/View;F)V"
                )
            return pat.subn(_repl, body)

        ctrl_src, n_al = _patch_method(ctrl_src, "updateControlViewAlpha()V", _hook_update_alpha)
        if n_al > 0:
            ctrl_changed = True
            hooks_applied += n_al

    if ctrl_changed:
        with open(header_ctrl_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(ctrl_src)
        print("[OK] Đã hook ControlCenterHeaderController (updateConstraint + updateControlViewAlpha)")

    # 3. Patch ControlCenterHeaderExpandController$controlCenterCallback$1.smali
    cb_changed = False
    if f"{HELPER_DESC}->onAppearanceChangedForController(" not in cb_src:
        def _hook_appearance(body: str) -> tuple[str, int]:
            pat = re.compile(
                r"(^[ \t]*check-cast (v\d+|p\d+), "
                r"Lcom/android/systemui/controlcenter/shade/CombinedHeaderController;)",
                re.MULTILINE,
            )
            def _repl(m: re.Match) -> str:
                ctrl_reg = m.group(2)
                return (
                    f"{m.group(1)}\n\n"
                    f"    invoke-static {{{ctrl_reg}, p1, p2}}, "
                    f"{HELPER_DESC}->onAppearanceChangedForController"
                    f"(Lcom/android/systemui/controlcenter/shade/CombinedHeaderController;ZZ)V"
                )
            return pat.subn(_repl, body, count=1)

        cb_src, n_app = _patch_method(cb_src, "onAppearanceChanged(ZZ)V", _hook_appearance)
        if n_app > 0:
            cb_changed = True
            hooks_applied += n_app

    if f"{HELPER_DESC}->syncTranslationYFromChild(" not in cb_src:
        def _hook_expansion(body: str) -> tuple[str, int]:
            m_date = re.search(
                r"iget-object (v\d+|p\d+), \w+, "
                r"Lcom/android/systemui/controlcenter/shade/CombinedHeaderController;"
                r"->controlCenterDateView:Lcom/android/systemui/statusbar/views/MiuiClock;",
                body,
            )
            if not m_date:
                return body, 0
            date_reg = m_date.group(1)
            pat = re.compile(
                r"(^[ \t]*invoke-virtual \{" + re.escape(date_reg) + r", (v\d+|p\d+)\}, "
                r"Landroid/widget/TextView;->setTranslationY\(F\)V)",
                re.MULTILINE,
            )
            def _repl(m: re.Match) -> str:
                ty_reg = m.group(2)
                return (
                    f"{m.group(1)}\n\n"
                    f"    invoke-static {{{date_reg}, {ty_reg}}}, "
                    f"{HELPER_DESC}->syncTranslationYFromChild(Landroid/view/View;F)V"
                )
            return pat.subn(_repl, body, count=1)

        cb_src, n_exp = _patch_method(cb_src, "onExpansionChanged(F)V", _hook_expansion)
        if n_exp > 0:
            cb_changed = True
            hooks_applied += n_exp

    if cb_changed:
        with open(expand_cb_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(cb_src)
        print("[OK] Đã hook ControlCenterHeaderExpandController$controlCenterCallback$1 (Folme fade + translationY)")

    # 4. Patch CombinedHeaderController$start$2$1$1.smali (optional header alpha ticker hook)
    if alpha_flow_path and alpha_src and f"{HELPER_DESC}->onHeaderAlpha(" not in alpha_src:
        pat_hdr = re.compile(
            r"(iget-object (v\d+|p\d+), \w+, "
            r"Lcom/android/systemui/controlcenter/shade/CombinedHeaderController;"
            r"->controlCenterHeaderView:Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderView;"
            r"(?:[ \t]*\n(?:[ \t]*\.line \d+)?)*"
            r"[ \t]*invoke-virtual \{\2, (v\d+|p\d+)\}, Landroid/view/ViewGroup;->setAlpha\(F\)V)",
            re.MULTILINE,
        )
        def _repl_hdr(m: re.Match) -> str:
            hdr_reg, alpha_reg = m.group(2), m.group(3)
            return (
                f"{m.group(1)}\n\n"
                f"    invoke-static {{{hdr_reg}, {alpha_reg}}}, "
                f"{HELPER_DESC}->onHeaderAlpha(Landroid/view/View;F)V"
            )
        new_alpha_src, n_hdr = pat_hdr.subn(_repl_hdr, alpha_src, count=1)
        if n_hdr > 0:
            with open(alpha_flow_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(new_alpha_src)
            hooks_applied += n_hdr
            print("[OK] Đã hook CombinedHeaderController$start$2$1$1 (onHeaderAlpha)")

    # 5. Patch ControlCenterHeaderView.smali (lifecycle attach/detach/visibility)
    if f"{HELPER_DESC}->onVisibilityChanged(" not in view_src:
        lifecycle_block = (
            "\n\n.method protected onAttachedToWindow()V\n"
            "    .locals 0\n\n"
            "    invoke-super {p0}, Landroidx/constraintlayout/widget/ConstraintLayout;->onAttachedToWindow()V\n\n"
            f"    invoke-static {{p0}}, {HELPER_DESC}->onVisibilityChanged(Landroid/view/View;)V\n\n"
            "    return-void\n"
            ".end method\n\n"
            ".method protected onDetachedFromWindow()V\n"
            "    .locals 0\n\n"
            f"    invoke-static {{p0}}, {HELPER_DESC}->onDetached(Landroid/view/View;)V\n\n"
            "    invoke-super {p0}, Landroidx/constraintlayout/widget/ConstraintLayout;->onDetachedFromWindow()V\n\n"
            "    return-void\n"
            ".end method\n\n"
            ".method protected onVisibilityChanged(Landroid/view/View;I)V\n"
            "    .locals 0\n\n"
            "    invoke-super {p0, p1, p2}, Landroidx/constraintlayout/widget/ConstraintLayout;->onVisibilityChanged(Landroid/view/View;I)V\n\n"
            f"    invoke-static {{p0}}, {HELPER_DESC}->onVisibilityChanged(Landroid/view/View;)V\n\n"
            "    return-void\n"
            ".end method\n"
        )
        with open(header_view_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(view_src.rstrip() + lifecycle_block)
        hooks_applied += 3
        print("[OK] Đã hook ControlCenterHeaderView (lifecycle attach/detach/visibility)")

    print(f"[OK] Control Center Header Info hoàn tất (hooks={hooks_applied}).")


def _handle_screen_never_timeout(work_dir: str, settings) -> None:
    """Patch KeyguardTimeoutListPreference / KeyguardTimeoutDropDownPreference (oled -> lcd).

    Locates ``KeyguardTimeoutListPreference.smali`` (A15/A16) and/or
    ``KeyguardTimeoutDropDownPreference.smali`` (A17) in ``Settings_apk_src`` and
    rewrites ``const-string[/jumbo] <reg>, "oled"`` -> ``"lcd"`` so OLED screens
    expose the "Never" screen timeout option.

    Args:
        work_dir: Working directory containing the project
        settings: Settings object (unused but required by handler signature)
    """
    import glob

    SETTINGS_APK_SRC_DIR_NAME = "Settings_apk_src"
    target_names = (
        "KeyguardTimeoutListPreference.smali",
        "KeyguardTimeoutDropDownPreference.smali",
    )

    print("\n[INFO] Đang sửa KeyguardTimeout*Preference.smali (oled -> lcd)...")

    settings_src_dir = os.path.join(work_dir, SETTINGS_APK_SRC_DIR_NAME)
    if not os.path.isdir(settings_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {settings_src_dir}. Hãy chạy export + decompile trước")
        return

    smali_files: list[str] = []
    for fname in target_names:
        pattern = os.path.join(settings_src_dir, "**", fname)
        smali_files.extend(sorted(glob.glob(pattern, recursive=True)))

    if not smali_files:
        print(
            f"\n[ERROR] Không tìm thấy file {' hoặc '.join(target_names)} "
            f"trong {settings_src_dir}"
        )
        return

    oled_pat = re.compile(r'(const-string(?:/jumbo)?[ \t]+[vp]\d+,[ \t]*)"oled"')

    total_replaced = 0
    for smali_file in smali_files:
        try:
            with open(smali_file, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as exc:
            print(f"\n[ERROR] Lỗi khi đọc {smali_file}: {exc}")
            continue

        new_content, replaced_count = oled_pat.subn(r'\1"lcd"', content)
        if replaced_count == 0:
            print(f"\n[WARN] Không tìm thấy const-string \"oled\" trong {smali_file}, bỏ qua")
            continue

        try:
            with open(smali_file, 'w', encoding='utf-8', errors='ignore') as f:
                f.write(new_content)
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
        
        # Step 1: Locate .locals N dynamically (A15 uses .locals 7, A16 uses .locals 8)
        locals_idx = -1
        orig_locals = -1
        for idx in range(ps + 1, pe + 1):
            m_loc = re.match(r"(\s*)\.locals\s+(\d+)\b", pr_lines[idx])
            if m_loc:
                locals_idx = idx
                orig_locals = int(m_loc.group(2))
                break

        if locals_idx == -1 or orig_locals < 0:
            print(f"\n[WARN] Không tìm thấy .locals trong initData của {os.path.basename(presenter_file)}")
            return

        # Step 2: Find const-string(/jumbo) vX, "cpu_item" and matching DeviceCardInfo->setKey
        start3_idx = -1
        str_reg = ""
        for idx in range(ps + 1, pe + 1):
            m_cpu = re.search(r'const-string(?:/jumbo)?\s+(v\d+),\s*"cpu_item"', pr_lines[idx])
            if m_cpu:
                start3_idx = idx
                str_reg = m_cpu.group(1)
                break

        if start3_idx == -1 or not str_reg:
            print(f"\n[WARN] Không tìm thấy dòng cpu_item trong {os.path.basename(presenter_file)}")
            return

        end3_idx = -1
        card_reg = ""
        set_key_re = re.compile(
            r"invoke-virtual\s+\{(v\d+),\s*" + re.escape(str_reg) + r"\},\s*"
            r"Lcom/android/settings/device/DeviceCardInfo;->setKey\(Ljava/lang/String;\)V"
        )
        for idx in range(start3_idx + 1, pe + 1):
            m_key = set_key_re.search(pr_lines[idx])
            if m_key:
                end3_idx = idx
                card_reg = m_key.group(1)
                break

        if end3_idx == -1 or not card_reg:
            print(f"\n[WARN] Không tìm thấy DeviceCardInfo setKey trong {os.path.basename(presenter_file)}")
            return

        # If the immediately preceding instruction is ParseMiShopDataUtils->setCpuInfo(str_reg),
        # replace from there so setCpuInfo is called once with ro.soc.model.
        replace_start = start3_idx
        set_cpu_re = re.compile(
            r"invoke-static\s+\{" + re.escape(str_reg) + r"\},\s*"
            r"Lcom/android/settings/device/ParseMiShopDataUtils;->setCpuInfo\(Ljava/lang/String;\)V"
        )
        for back in range(start3_idx - 1, max(ps, start3_idx - 6), -1):
            stripped = pr_lines[back].strip()
            if not stripped or stripped.startswith(".line "):
                continue
            if set_cpu_re.search(stripped):
                replace_start = back
            break

        # Allocate one fresh scratch register v{orig_locals} and bump .locals by 1
        tmp_reg = f"v{orig_locals}"
        indent_loc = pr_lines[locals_idx][:len(pr_lines[locals_idx]) - len(pr_lines[locals_idx].lstrip())]
        pr_lines[locals_idx] = f"{indent_loc}.locals {orig_locals + 1}\n"

        new_block = [
            f'    const-string {str_reg}, "ro.soc.model"\n',
            "\n",
            f'    const-string {tmp_reg}, ""\n',
            "\n",
            f"    invoke-static {{{str_reg}, {tmp_reg}}}, Landroid/os/SystemProperties;->get(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n",
            "\n",
            f"    move-result-object {str_reg}\n",
            "\n",
            f"    invoke-static {{{str_reg}}}, Lcom/android/settings/device/ParseMiShopDataUtils;->setCpuInfo(Ljava/lang/String;)V\n",
            "\n",
            f"    invoke-virtual {{{card_reg}, {str_reg}}}, Lcom/android/settings/device/DeviceCardInfo;->setValue(Ljava/lang/String;)V\n",
            "\n",
            f'    const-string {str_reg}, "cpu_item"\n',
            "\n",
            f"    invoke-virtual {{{card_reg}, {str_reg}}}, Lcom/android/settings/device/DeviceCardInfo;->setKey(Ljava/lang/String;)V\n",
        ]

        pr_lines[replace_start:end3_idx + 1] = new_block
        pr_lines.insert(ps + 1, "    # device_spes_cpu_patched\n")

        with open(presenter_file, 'w', encoding='utf-8', errors='ignore') as f:
            f.writelines(pr_lines)

        print(
            f"\n[OK] Đã patch {os.path.basename(presenter_file)}: "
            f"initData (cpu -> ro.soc.model, str={str_reg}, card={card_reg}, locals={orig_locals}->{orig_locals + 1})"
        )
    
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


# ---------------------------------------------------------------------------
# Headless Orchestrator (Stage 4.6)
# ---------------------------------------------------------------------------

SYSTEMUI_MOD_KEYS: tuple[str, ...] = (
    "fix_earlier_notification",
    "clock_color_style",
    "clock_seconds",
    "fix_notification_systemui",
    "max_fps",
    "dual_signal",
    "cc_header_info",
)

SETTINGS_MOD_KEYS: tuple[str, ...] = (
    "replace_logo_hyperur",
    "screen_never_timeout",
    "google_show_up",
    "device_spes_info",
    "my_device_hero_bg",
    "my_account_banner",
    "settings_glass",
)

# --- PowerKeeper Extended Mods (A15 + A16 compatible) ---

_PK_WHITELIST_PKGS: tuple[str, ...] = (
    "com.zing.zalo",
    "com.facebook.orca",
    "com.facebook.katana",
    "com.facebook.lite",
    "org.telegram.messenger",
    "org.telegram.messenger.web",
    "com.whatsapp",
    "com.whatsapp.w4b",
    "com.discord",
    "com.instagram.android",
    "com.locket.Locket",
    "com.google.android.gm",
    "com.viber.voip",
    "jp.naver.line.android",
    "com.vnid",
)


def _pk_stub_method(file_path: str, method_sig_regex: str, return_kind: str = "void") -> int:
    """Replace non-abstract/non-native matching smali method bodies with a safe minimal stub."""
    if not file_path or not os.path.isfile(file_path):
        return 0
    with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
        content = fh.read()

    if return_kind == "void":
        stub_body = "\n    # UR-PK-STUB\n    .locals 0\n\n    return-void\n"
    elif return_kind == "false":
        stub_body = "\n    # UR-PK-STUB\n    .locals 1\n\n    const/4 v0, 0x0\n\n    return v0\n"
    elif return_kind == "true":
        stub_body = "\n    # UR-PK-STUB\n    .locals 1\n\n    const/4 v0, 0x1\n\n    return v0\n"
    elif return_kind == "null":
        stub_body = "\n    # UR-PK-STUB\n    .locals 1\n\n    const/4 v0, 0x0\n\n    return-object v0\n"
    else:
        raise ValueError(f"Unsupported return_kind: {return_kind}")

    pattern = re.compile(
        r"(^\.method\s+[^\r\n]*?" + method_sig_regex + r"[ \t]*\r?\n)(.*?)(\.end method)",
        re.MULTILINE | re.DOTALL,
    )
    count = 0

    def _repl(match: re.Match) -> str:
        nonlocal count
        header, body, end_tag = match.group(1), match.group(2), match.group(3)
        if " abstract " in header or " native " in header:
            return match.group(0)
        if "# UR-PK-STUB" in body:
            return match.group(0)
        count += 1
        return f"{header}{stub_body}{end_tag}"

    new_content = pattern.sub(_repl, content)
    if count > 0 and new_content != content:
        with open(file_path, "w", encoding="utf-8", errors="ignore", newline="") as fh:
            fh.write(new_content)
    return count


def _pk_read_maybe_b64_json(path: str) -> tuple[dict | None, bool]:
    """Read a plain JSON or Base64-encoded JSON config file."""
    if not os.path.isfile(path):
        return (None, False)
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            raw = fh.read().strip()
        if not raw:
            return (None, False)
        if raw.startswith("{"):
            return (json.loads(raw), False)
        decoded = base64.b64decode(raw).decode("utf-8", errors="ignore")
        return (json.loads(decoded), True)
    except Exception:
        return (None, False)


def _pk_write_maybe_b64_json(path: str, data: dict, was_b64: bool) -> bytes:
    """Write JSON config back in its original plain or Base64 encoding and return written bytes."""
    json_bytes = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    out_bytes = base64.encodebytes(json_bytes) if was_b64 else json_bytes
    with open(path, "wb") as fh:
        fh.write(out_bytes)
    return out_bytes


def _pk_update_local_config_md5(assets_dir: str, local_cfg_bytes: bytes) -> None:
    """Refresh ``local.config.md5`` so CloudUpdateReceiver imports modified ``local.config``."""
    if not os.path.isdir(assets_dir):
        return
    md5_hex = hashlib.md5(local_cfg_bytes).hexdigest()
    md5_path = os.path.join(assets_dir, "local.config.md5")
    with open(md5_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"{md5_hex}  md5_checklist\n")


def _pk_clean_fps_json(data: dict) -> bool:
    """Clear 60Hz/90Hz app throttle lists while preserving LTPO touch-idle VRR configs."""
    changed = False
    for grp_key in ("fps_group", "fps_smart_group"):
        grp = data.get(grp_key)
        if isinstance(grp, dict):
            for sub in ("list60", "list90"):
                if sub in grp and grp[sub] != "":
                    grp[sub] = ""
                    changed = True

    for str_key in ("fps_top_video_pkg", "fps_top_video_idle_pkg", "map_fps_group", "display_fps_group"):
        if str_key in data and isinstance(data[str_key], str) and data[str_key] != "":
            data[str_key] = ""
            changed = True

    low_grp = data.get("low_fps_group")
    if isinstance(low_grp, dict):
        for k, v in (
            ("lowFpsSwitch", "false"),
            ("blacklistAtyName_camera", ""),
            ("blacklistAtyName_lowfps", ""),
            ("blacklistAtyName_vr", ""),
            ("appletsAtyName", ""),
        ):
            if k in low_grp and low_grp[k] != v:
                low_grp[k] = v
                changed = True

    ia_grp = data.get("input_audio_group")
    if isinstance(ia_grp, dict):
        for k, v in (
            ("inputSwitch", False),
            ("audioSwitch", False),
            ("input_list60", ""),
            ("audio_list60", ""),
        ):
            if k in ia_grp and ia_grp[k] != v:
                ia_grp[k] = v
                changed = True

    sv_grp = data.get("fps_top_short_video_pkg")
    if isinstance(sv_grp, dict):
        for k, v in (("shortVideoSwitch", "false"), ("pkgName", "")):
            if k in sv_grp and sv_grp[k] != v:
                sv_grp[k] = v
                changed = True

    fs_grp = data.get("full_screen_fps_group")
    if isinstance(fs_grp, dict):
        for k, v in (("full_screen", ""), ("video_lower_fps", "")):
            if k in fs_grp and fs_grp[k] != v:
                fs_grp[k] = v
                changed = True

    return changed


def _handle_disable_cloud_powerkeeper(work_dir, settings=None):
    """Disable PowerKeeper background Cloud Control sync & HTTP fetches (A15 + A16)."""
    print("\n[disable_cloud_powerkeeper]")
    apk_src_dir = os.path.join(work_dir, "PowerKeeper_apk_src")
    if not os.path.isdir(apk_src_dir):
        print(f"[ERROR] Không tìm thấy {apk_src_dir}")
        return

    patched = 0
    job_smali = _find_smali(apk_src_dir, "CloudUpdateJobService.smali")
    if job_smali:
        patched += _pk_stub_method(job_smali, r"scheduleCloudUpdateJob\(Landroid/content/Context;\)V", "void")
        patched += _pk_stub_method(job_smali, r"scheduleJob\(Landroid/content/Context;J\)Z", "false")
        patched += _pk_stub_method(job_smali, r"onStartJob\(Landroid/app/job/JobParameters;\)Z", "false")
    else:
        print("[WARN] Không tìm thấy CloudUpdateJobService.smali")

    http_smali = _find_smali(apk_src_dir, "HttpUtils.smali")
    if http_smali:
        patched += _pk_stub_method(http_smali, r"httpGet\(Ljava/lang/String;Ljava/lang/String;\)Ljava/lang/String;", "null")
        patched += _pk_stub_method(
            http_smali,
            r"httpGet\(\[I\[Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;\)Ljava/lang/String;",
            "null",
        )
        patched += _pk_stub_method(http_smali, r"loadFile\(Ljava/lang/String;Ljava/lang/String;\)Z", "false")
    else:
        print("[WARN] Không tìm thấy HttpUtils.smali")

    print(f"[OK] disable_cloud_powerkeeper: đã stub {patched} method(s)")


def _patch_display_frame_setting_unlock_smart_fps(file_path: str) -> bool:
    """Lift 60Hz caps for multitask/thermal/short_video/map/input/video_lower in setScreenEffect(II)V."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
        content = fh.read()

    marker = "# UnlockSmartFps: lift 60Hz caps"
    method_pat = re.compile(r"^\.method\s+[^\r\n]*\bsetScreenEffect\(II\)V[ \t]*\r?\n", re.MULTILINE)
    end_pat = re.compile(r"^\.end method\b", re.MULTILINE)
    locals_pat = re.compile(r"([ \t]*)\.(locals|registers)\s+(\d+)")
    anchor = "iget-boolean v0, p0, Lcom/miui/powerkeeper/statemachine/DisplayFrameSetting;->FPS_SWITCH_DEFAULT:Z"

    m = method_pat.search(content)
    if m is None:
        print("[WARN] unlock_smart_fps: không tìm thấy setScreenEffect(II)V")
        return False
    m_end = end_pat.search(content, m.end())
    if m_end is None:
        return False

    body = content[m.end():m_end.start()]
    if marker in body:
        print("[OK] unlock_smart_fps: setScreenEffect(II)V đã được patch trước đó")
        return True

    anchor_idx = body.find(anchor)
    if anchor_idx < 0:
        print("[WARN] unlock_smart_fps: không tìm thấy FPS_SWITCH_DEFAULT trong setScreenEffect(II)V")
        return False

    insert_block = (
        f"    {marker}\n"
        "    const/16 v0, 0x5a\n\n"
        "    if-ge p1, v0, :cond_usf_done\n\n"
        "    const/16 v0, 0x3c\n\n"
        "    invoke-virtual {p0}, Lcom/miui/powerkeeper/statemachine/DisplayFrameSetting;->getUserFps()I\n\n"
        "    move-result v1\n\n"
        "    if-eq v1, v0, :cond_usf_done\n\n"
        "    const/16 v0, 0xfb\n\n"
        "    if-eq p2, v0, :cond_usf_boost\n\n"
        "    const/16 v0, 0xfd\n\n"
        "    if-eq p2, v0, :cond_usf_boost\n\n"
        "    const/16 v0, 0x103\n\n"
        "    if-eq p2, v0, :cond_usf_boost\n\n"
        "    const/16 v0, 0x109\n\n"
        "    if-eq p2, v0, :cond_usf_boost\n\n"
        "    const/16 v0, 0x10e\n\n"
        "    if-eq p2, v0, :cond_usf_boost\n\n"
        "    const/16 v0, 0x10f\n\n"
        "    if-ne p2, v0, :cond_usf_done\n\n"
        "    :cond_usf_boost\n"
        "    invoke-virtual {p0}, Lcom/miui/powerkeeper/statemachine/DisplayFrameSetting;->getMaxFPS()I\n\n"
        "    move-result p1\n\n"
        "    const/16 p2, 0xf9\n\n"
        "    :cond_usf_done\n    "
    )
    body = body[:anchor_idx] + insert_block + body[anchor_idx:]

    loc_m = locals_pat.search(body)
    if loc_m is not None:
        indent, kind, count = loc_m.group(1), loc_m.group(2), int(loc_m.group(3))
        min_count = 2 if kind == "locals" else 5
        if count < min_count:
            body = body[:loc_m.start()] + f"{indent}.{kind} {min_count}" + body[loc_m.end():]

    new_content = content[:m.end()] + body + content[m_end.start():]
    with open(file_path, "w", encoding="utf-8", errors="ignore", newline="") as fh:
        fh.write(new_content)
    print("[OK] unlock_smart_fps: đã patch setScreenEffect(II)V trong DisplayFrameSetting.smali")
    return True


def _handle_unlock_smart_fps(work_dir, settings=None):
    """Unlock dynamic 120Hz/144Hz across apps while preserving LTPO idle VRR (A15 + A16)."""
    print("\n[unlock_smart_fps]")
    apk_src_dir = os.path.join(work_dir, "PowerKeeper_apk_src")
    if not os.path.isdir(apk_src_dir):
        print(f"[ERROR] Không tìm thấy {apk_src_dir}")
        return

    assets_dir = os.path.join(apk_src_dir, "root", "assets")
    cleaned_cfgs = 0
    if os.path.isdir(assets_dir):
        smartfps_dir = os.path.join(assets_dir, "smartfps")
        if os.path.isdir(smartfps_dir):
            for dirpath, _dirnames, filenames in os.walk(smartfps_dir):
                for fname in filenames:
                    if fname == "fps_local.config":
                        fp = os.path.join(dirpath, fname)
                        data, was_b64 = _pk_read_maybe_b64_json(fp)
                        if isinstance(data, dict) and _pk_clean_fps_json(data):
                            _pk_write_maybe_b64_json(fp, data, was_b64)
                            cleaned_cfgs += 1

        overlay_dir = os.path.join(assets_dir, "overlay")
        if os.path.isdir(overlay_dir):
            for dirpath, _dirnames, filenames in os.walk(overlay_dir):
                for fname in filenames:
                    if fname == "local.config":
                        fp = os.path.join(dirpath, fname)
                        data, was_b64 = _pk_read_maybe_b64_json(fp)
                        if isinstance(data, dict) and _pk_clean_fps_json(data):
                            _pk_write_maybe_b64_json(fp, data, was_b64)
                            cleaned_cfgs += 1

        root_local = os.path.join(assets_dir, "local.config")
        if os.path.isfile(root_local):
            data, was_b64 = _pk_read_maybe_b64_json(root_local)
            if isinstance(data, dict) and _pk_clean_fps_json(data):
                out_bytes = _pk_write_maybe_b64_json(root_local, data, was_b64)
                _pk_update_local_config_md5(assets_dir, out_bytes)
                cleaned_cfgs += 1

    dfs_smali = _find_smali(apk_src_dir, "DisplayFrameSetting.smali")
    stubbed = 0
    if dfs_smali:
        for sig in (
            r"parseLowFpsAppFromDb\(Ljava/lang/String;Landroid/util/ArraySet;\)V",
            r"parseMapFpsAppFromDb\(Ljava/lang/String;Landroid/util/ArraySet;\)V",
            r"parseTopShortVideoAppFromDb\(Ljava/lang/String;Landroid/util/ArraySet;\)V",
            r"parseTopSmartAppFromDb\(Ljava/lang/String;Landroid/util/ArraySet;\)V",
            r"parseTopVideoAppFromDb\(Ljava/lang/String;Landroid/util/ArraySet;\)V",
        ):
            stubbed += _pk_stub_method(dfs_smali, sig, "void")
        _patch_display_frame_setting_unlock_smart_fps(dfs_smali)
    else:
        print("[WARN] unlock_smart_fps: không tìm thấy DisplayFrameSetting.smali")

    print(f"[OK] unlock_smart_fps: đã dọn {cleaned_cfgs} FPS config(s), stub {stubbed} DB parser(s)")


def _handle_anti_kill_powerkeeper(work_dir, settings=None):
    """Disable aggressive PowerKeeper background/camera/night kills and whitelist messaging apps."""
    print("\n[anti_kill_powerkeeper]")
    apk_src_dir = os.path.join(work_dir, "PowerKeeper_apk_src")
    if not os.path.isdir(apk_src_dir):
        print(f"[ERROR] Không tìm thấy {apk_src_dir}")
        return

    patched = 0
    kill_cam = _find_smali(apk_src_dir, "KillCameraReceiver.smali")
    if kill_cam:
        patched += _pk_stub_method(kill_cam, r"onReceive\(Landroid/content/Context;Landroid/content/Intent;\)V", "void")

    force_doze = _find_smali(apk_src_dir, "ForceDozeController.smali")
    if force_doze:
        patched += _pk_stub_method(force_doze, r"removeWhiteListAppsIfEnterForceIdle\(\)V", "void")
        patched += _pk_stub_method(force_doze, r"forceToIdle\(\)V", "void")

    psm = _find_smali(apk_src_dir, "PowerStateMachine.smali")
    if psm:
        patched += _pk_stub_method(psm, r"getKillAppEnable\(\)Z", "false")
        patched += _pk_stub_method(psm, r"getNightKillAppEnable\(\)Z", "false")
        patched += _pk_stub_method(psm, r"clearAppWhenScreenOffTimeOut\(\)V", "void")
        patched += _pk_stub_method(psm, r"clearAppWhenScreenOffTimeOutInNight\(\)V", "void")
        patched += _pk_stub_method(psm, r"clearUnactiveApps\(Landroid/content/Context;\)V", "void")

    pcc = _find_smali(apk_src_dir, "PowerCheckerController.smali")
    if pcc:
        patched += _pk_stub_method(pcc, r"autoKillApp\(ILjava/lang/String;\)Z", "false")
        patched += _pk_stub_method(pcc, r"clearApp\(\)V", "void")

    assets_dir = os.path.join(apk_src_dir, "root", "assets")
    wl_added_abnormal = 0
    wl_added_local = 0

    abnormal_path = os.path.join(assets_dir, "abnormal_consume.config")
    if os.path.isfile(abnormal_path):
        try:
            with open(abnormal_path, "r", encoding="utf-8", errors="ignore") as fh:
                outer = json.load(fh)
            if isinstance(outer, dict) and isinstance(outer.get("app_list"), str):
                app_list = json.loads(outer["app_list"])
                if isinstance(app_list, list):
                    existing = {item.get("app_name") for item in app_list if isinstance(item, dict)}
                    for pkg in _PK_WHITELIST_PKGS:
                        if pkg not in existing:
                            app_list.append(
                                {
                                    "app_name": pkg,
                                    "policy_list": [
                                        {"type": 1, "policy": {"action": 0}},
                                        {"type": 2, "policy": {"action": 0}},
                                        {"type": 4, "policy": {"action": 0}},
                                        {"type": 5, "policy": {"action": 0}},
                                    ],
                                }
                            )
                            wl_added_abnormal += 1
                    if wl_added_abnormal > 0:
                        outer["app_list"] = json.dumps(app_list, ensure_ascii=False, separators=(",", ":"))
                        with open(abnormal_path, "w", encoding="utf-8", newline="\n") as fh:
                            json.dump(outer, fh, ensure_ascii=False, indent=2)
                            fh.write("\n")
        except Exception as exc:
            print(f"[WARN] anti_kill_powerkeeper: không thể patch abnormal_consume.config: {exc}")

    local_path = os.path.join(assets_dir, "local.config")
    if os.path.isfile(local_path):
        data, was_b64 = _pk_read_maybe_b64_json(local_path)
        if isinstance(data, dict) and isinstance(data.get("app_list"), list):
            existing = {item.get("app_name") for item in data["app_list"] if isinstance(item, dict)}
            for pkg in _PK_WHITELIST_PKGS:
                if pkg not in existing:
                    data["app_list"].append(
                        {
                            "app_name": pkg,
                            "added": True,
                            "group_id": 5,
                            "action_list": [
                                {"action_key": "set_data_connection", "action_value": True},
                                {"action_key": "set_location", "action_value": True},
                                {"action_key": "location_delay_hot", "action_value": "-2"},
                                {"action_key": "kill_delay_hot", "action_value": "-2"},
                                {"action_key": "kill_delay", "action_value": "-2"},
                            ],
                        }
                    )
                    wl_added_local += 1
            if wl_added_local > 0:
                out_bytes = _pk_write_maybe_b64_json(local_path, data, was_b64)
                _pk_update_local_config_md5(assets_dir, out_bytes)

    base_cfg_path = os.path.join(assets_dir, "union_power", "common", "base.config")
    if os.path.isfile(base_cfg_path):
        bdata, was_b64 = _pk_read_maybe_b64_json(base_cfg_path)
        if isinstance(bdata, dict) and isinstance(bdata.get("clear_unactive_music_apps"), dict):
            if bdata["clear_unactive_music_apps"].get("fucSwitch") != "false":
                bdata["clear_unactive_music_apps"]["fucSwitch"] = "false"
                _pk_write_maybe_b64_json(base_cfg_path, bdata, was_b64)

    print(
        f"[OK] anti_kill_powerkeeper: stub {patched} method(s), "
        f"whitelist +{wl_added_abnormal} (abnormal_consume) / +{wl_added_local} (local.config)"
    )


def _handle_disable_telemetry_powerkeeper(work_dir, settings=None):
    """Disable OneTrack/PubSub telemetry, thermal log upload, and A16 DFS/BPF reporting."""
    print("\n[disable_telemetry_powerkeeper]")
    apk_src_dir = os.path.join(work_dir, "PowerKeeper_apk_src")
    if not os.path.isdir(apk_src_dir):
        print(f"[ERROR] Không tìm thấy {apk_src_dir}")
        return

    patched = 0
    privacy_smali = _find_smali(apk_src_dir, "TrackerManager$PrivacyPolicy.smali")
    if privacy_smali:
        patched += _pk_stub_method(privacy_smali, r"isAllowTrack\(\)Z", "false")
        patched += _pk_stub_method(privacy_smali, r"isPubSubDisable\(\)Z", "true")

    uploader_smali = _find_smali(apk_src_dir, "ThermalLogUploader.smali")
    if uploader_smali:
        patched += _pk_stub_method(uploader_smali, r"uploadFiles\(\)V", "void")
        patched += _pk_stub_method(uploader_smali, r"uploadFile\(Ljava/lang/String;Ljava/io/File;\)V", "void")

    greenify_smali = _find_smali(apk_src_dir, "GreenifyService.smali")
    if greenify_smali:
        patched += _pk_stub_method(greenify_smali, r"LogDetailsWakeUpData\(Landroid/os/Bundle;\)V", "void")
        patched += _pk_stub_method(greenify_smali, r"LogWakeupData\(Landroid/os/Bundle;\)V", "void")

    onetrack_smali = _find_smali(apk_src_dir, "PowerOnetrackManager.smali")
    if onetrack_smali:
        patched += _pk_stub_method(onetrack_smali, r"onCreate\(\)V", "void")

    # A16-specific telemetry (gracefully skipped on A15)
    fault_smali = _find_smali(apk_src_dir, "FaultReporter.smali")
    if fault_smali:
        patched += _pk_stub_method(fault_smali, r"reportFault\(Lcom/miui/misight/MiEvent;\)V", "void")
        patched += _pk_stub_method(fault_smali, r"reportFault\(Lcom/miui/powerkeeper/dfs/fault/Fault;\)V", "void")
        patched += _pk_stub_method(
            fault_smali, r"upToMiSightAppFault\(Lcom/miui/powerkeeper/dfs/fault/AppFault;\)V", "void"
        )

    bpf_smali = _find_smali(apk_src_dir, "BpfDataReceiver.smali")
    if bpf_smali:
        patched += _pk_stub_method(bpf_smali, r"onReceive\(Landroid/content/Context;Landroid/content/Intent;\)V", "void")

    print(f"[OK] disable_telemetry_powerkeeper: đã stub {patched} method(s)")


POWERKEEPER_MOD_KEYS: tuple[str, ...] = (
    "max_fps",
    "unlock_smart_fps",
    "thermal_manager",
    "fix_notification_powerkeeper",
    "disable_cloud_powerkeeper",
    "anti_kill_powerkeeper",
    "disable_telemetry_powerkeeper",
)

JOYOSE_MOD_KEYS: tuple[str, ...] = (
    "max_fps",
)

PROVISION_MOD_KEYS: tuple[str, ...] = (
    "google_services_default",
    "replace_logo_hyperur",
)

CONTACTS_MOD_KEYS: tuple[str, ...] = (
    "contacts_glass",
)

MMS_MOD_KEYS: tuple[str, ...] = (
    "mms_glass",
)

PLUGIN_MOD_KEYS: tuple[str, ...] = (
    "plugin_slider_percent",
    "plugin_liquid_glass",
    "plugin_media_blur",
)

ALL_APK_MOD_KEYS: tuple[str, ...] = (
    "fix_earlier_notification",
    "clock_color_style",
    "clock_seconds",
    "fix_notification_systemui",
    "max_fps",
    "dual_signal",
    "cc_header_info",
    "unlock_smart_fps",
    "replace_logo_hyperur",
    "screen_never_timeout",
    "google_show_up",
    "device_spes_info",
    "my_device_hero_bg",
    "my_account_banner",
    "settings_glass",
    "thermal_manager",
    "fix_notification_powerkeeper",
    "disable_cloud_powerkeeper",
    "anti_kill_powerkeeper",
    "disable_telemetry_powerkeeper",
    "google_services_default",
    "contacts_glass",
    "mms_glass",
    "plugin_slider_percent",
    "plugin_liquid_glass",
    "plugin_media_blur",
)

_SYSTEMUI_HANDLERS: dict[str, str] = {
    "fix_earlier_notification": "_handle_fix_earlier_notification",
    "clock_color_style": "_handle_clock_color_style",
    "clock_seconds": "_handle_clock_seconds",
    "fix_notification_systemui": "_handle_fix_notification_systemui",
    "max_fps": "_handle_max_fps_systemui",
    "dual_signal": "_handle_dual_signal",
    "cc_header_info": "_handle_cc_header_info",
}

_SETTINGS_HANDLERS: dict[str, str] = {
    "replace_logo_hyperur": "_handle_replace_logo_hyperur",
    "screen_never_timeout": "_handle_screen_never_timeout",
    "google_show_up": "_handle_google_show_up",
    "device_spes_info": "_handle_device_spes_info",
    "my_device_hero_bg": "_handle_my_device_hero_bg",
    "my_account_banner": "_handle_my_account_banner",
    "settings_glass": "_handle_settings_glass",
}

_POWERKEEPER_HANDLERS: dict[str, str] = {
    "max_fps": "_handle_max_fps",
    "unlock_smart_fps": "_handle_unlock_smart_fps",
    "thermal_manager": "_handle_thermal_manager",
    "fix_notification_powerkeeper": "_handle_fix_notification_powerkeeper",
    "disable_cloud_powerkeeper": "_handle_disable_cloud_powerkeeper",
    "anti_kill_powerkeeper": "_handle_anti_kill_powerkeeper",
    "disable_telemetry_powerkeeper": "_handle_disable_telemetry_powerkeeper",
}

_JOYOSE_HANDLERS: dict[str, str] = {
    "max_fps": "_handle_max_fps_joyose",
}

_PROVISION_HANDLERS: dict[str, str] = {
    "google_services_default": "_handle_google_services_default",
    "replace_logo_hyperur": "_handle_replace_logo_provision",
}

_CONTACTS_HANDLERS: dict[str, str] = {
    "contacts_glass": "_handle_contacts_glass",
}

_MMS_HANDLERS: dict[str, str] = {
    "mms_glass": "_handle_mms_glass",
}

_PLUGIN_HANDLERS: dict[str, str] = {
    "plugin_slider_percent": "_handle_plugin_slider_percent",
    "plugin_liquid_glass": "_handle_plugin_liquid_glass",
    "plugin_media_blur": "_handle_plugin_media_blur",
}


# ---------------------------------------------------------------------------
# Provision.apk HyperUR logo replacement (A15 / A16 / A17)
# ---------------------------------------------------------------------------

def _extract_hyperur_logo_path0(logo_xml_path: str) -> str | None:
    """Extract the primary HyperUR silhouette ``pathData`` from ``xiaomi_os_logo.xml``."""
    import xml.etree.ElementTree as ET

    if not os.path.isfile(logo_xml_path):
        return None
    try:
        root = ET.parse(logo_xml_path).getroot()
    except Exception as exc:
        print(f"[ERROR] Provision logo: không đọc được {logo_xml_path}: {exc}")
        return None
    ns = "{http://schemas.android.com/apk/res/android}"
    for child in root:
        if child.tag.endswith("path"):
            pd = child.attrib.get(ns + "pathData")
            if pd:
                return pd
    return None


def _build_hyperur_vector_xml(
    path_data: str,
    fill_color: str,
    fill_alpha: str | None = None,
    size_dp: str = "1095.0dp",
) -> str:
    alpha_attr = f'\n        android:fillAlpha="{fill_alpha}"' if fill_alpha else ""
    return (
        "<?xml version='1.0' encoding='utf-8' ?>\n"
        f'<vector android:height="{size_dp}"\n'
        f'        android:width="{size_dp}"\n'
        '        android:viewportWidth="1095.0"\n'
        '        android:viewportHeight="1095.0"\n'
        '        xmlns:android="http://schemas.android.com/apk/res/android">\n'
        f'  <path android:fillColor="{fill_color}"{alpha_attr}\n'
        '        android:fillType="evenOdd"\n'
        f'        android:pathData="{path_data}" />\n'
        '</vector>\n'
    )


def _is_white_vector_logo(xml_path: str) -> bool:
    """Return True when the existing Provision vector logo uses white fill (e.g. A15)."""
    try:
        with open(xml_path, "r", encoding="utf-8", errors="ignore") as fh:
            txt = fh.read()
    except OSError:
        return False
    m = re.search(r'android:fillColor="(#[0-9a-fA-F]{6,8})"', txt)
    if not m:
        return False
    hex_val = m.group(1).lstrip("#").lower()
    if len(hex_val) == 8:
        hex_val = hex_val[2:]
    return hex_val == "ffffff"


def _handle_replace_logo_provision(work_dir: str, settings=None) -> None:
    """Replace Setup Wizard (Provision.apk) OS logos with the HyperUR logo across A15/A16/A17.

    Handles:
      - A15/A16 vector drawables (``new_logo_image.xml`` auto-detecting white on A15 vs dark on A16,
        ``drawable-sw600dp-xhdpi/new_logo_image.xml``, ``new_logo_image_lite.xml``, ``logo_image.xml``,
        ``ic_sub_image.xml``)
      - A17 GPU liquid-glass shader textures (``drawable-nodpi/main_logo.png`` + ``main_logo_udf.png``)
        plus fallback/complete/flip/sub-screen vector drawables (``provision_os_logo.xml``,
        ``logo_image_end.xml``, ``logo_image_startup.xml``, ``logo_image.xml``, ``ic_sub_image.xml``)
      - Balanced square logo dimensions in ``values/dimens.xml`` and startup/complete/flip/sub-screen layouts
    """
    PROVISION_APK_SRC_DIR_NAME = "Provision_apk_src"
    print("\n[INFO] Đang thay thế logo HyperUR cho Provision.apk...")

    prov_src_dir = os.path.join(work_dir, PROVISION_APK_SRC_DIR_NAME)
    res_dir = os.path.join(prov_src_dir, "resources", "package_1", "res")
    if not os.path.isdir(res_dir):
        print(f"[ERROR] Không tìm thấy thư mục res tại {res_dir}")
        return

    src_logo_xml = os.path.join(cwd_path, "bin", "logo", "drawable", "xiaomi_os_logo.xml")
    path0 = _extract_hyperur_logo_path0(src_logo_xml)
    if not path0:
        print(f"[ERROR] Không tìm thấy vector pathData trong {src_logo_xml}")
        return

    replaced_drawables = 0

    # 1. Auto-colored new_logo_image.xml (A15 white vs A16 dark)
    for rel in (
        os.path.join("drawable", "new_logo_image.xml"),
        os.path.join("drawable-sw600dp-xhdpi", "new_logo_image.xml"),
    ):
        target = os.path.join(res_dir, rel)
        if os.path.isfile(target):
            if _is_white_vector_logo(target):
                xml_out = _build_hyperur_vector_xml(path0, "#FFFFFFFF")
            else:
                xml_out = _build_hyperur_vector_xml(path0, "#FF242424", "0.88")
            with open(target, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(xml_out)
            replaced_drawables += 1
            print(f"[OK] Provision logo: đã thay {rel}")

    # 2. Fixed-tone vector drawables (only replaced if already present in APK)
    vector_targets: tuple[tuple[str, str, str | None], ...] = (
        (os.path.join("drawable", "new_logo_image_lite.xml"), "#FF030303", "0.85"),
        (os.path.join("drawable", "logo_image.xml"), "#FF030303", None),
        (os.path.join("drawable", "ic_sub_image.xml"), "#FFFFFFFF", None),
        (os.path.join("drawable", "provision_os_logo.xml"), "#FFFFFFFF", None),
        (os.path.join("drawable", "logo_image_end.xml"), "#FFFFFFFF", None),
        (os.path.join("drawable-sw600dp-xhdpi", "logo_image_end.xml"), "#FFFFFFFF", None),
        (os.path.join("drawable", "logo_image_startup.xml"), "#FF242424", "0.88"),
        (os.path.join("drawable-sw600dp-xhdpi", "logo_image_startup.xml"), "#FF242424", "0.88"),
    )
    for rel, fill_color, fill_alpha in vector_targets:
        target = os.path.join(res_dir, rel)
        if os.path.isfile(target):
            with open(target, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(_build_hyperur_vector_xml(path0, fill_color, fill_alpha))
            replaced_drawables += 1
            print(f"[OK] Provision logo: đã thay {rel}")

    # 3. A17 liquid-glass AGSL shader textures (main_logo.png + main_logo_udf.png)
    prov_asset_dir = os.path.join(cwd_path, "bin", "provision_logo")
    for png_name in ("main_logo.png", "main_logo_udf.png"):
        dst_png = os.path.join(res_dir, "drawable-nodpi", png_name)
        src_png = os.path.join(prov_asset_dir, png_name)
        if os.path.isfile(dst_png) and os.path.isfile(src_png):
            shutil.copy2(src_png, dst_png)
            replaced_drawables += 1
            print(f"[OK] Provision logo: đã thay drawable-nodpi/{png_name}")

    # 4. Adjust square logo dimensions in values/dimens.xml (only existing keys)
    dimens_path = os.path.join(res_dir, "values", "dimens.xml")
    if os.path.isfile(dimens_path):
        with open(dimens_path, "r", encoding="utf-8") as fh:
            dimens_txt = fh.read()
        dimen_updates = {
            "startup_logo_width_thirteen": "260.0dp",
            "startup_logo_height_thirteen": "260.0dp",
            "startup_logo_width_thirteen_flip": "140.0dp",
            "startup_logo_height_thirteen_flip": "140.0dp",
            "congratulation_logo_width": "265.0dp",
            "congratulation_logo_height": "246.0dp",
            "congratulation_logo_center_offset": "-123.0dp",
        }
        updated_dimens = 0
        for name, val in dimen_updates.items():
            pat = re.compile(rf'(<dimen\s+name="{re.escape(name)}"[^>]*>)[^<]+(</dimen>)')
            new_txt, n = pat.subn(rf'\g<1>{val}\g<2>', dimens_txt)
            if n > 0:
                dimens_txt = new_txt
                updated_dimens += n
        if updated_dimens > 0:
            with open(dimens_path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(dimens_txt)
            print(f"[OK] Provision logo: đã cập nhật {updated_dimens} dimens trong values/dimens.xml")

    # 5. Adjust vertical spacing / sub-screen logo size in layouts (idempotent)
    startup_new = os.path.join(res_dir, "layout", "startup_layout_new.xml")
    if os.path.isfile(startup_new):
        with open(startup_new, "r", encoding="utf-8") as fh:
            txt = fh.read()
        parts = txt.split('android:layout_weight="40.0"')
        if len(parts) == 3:
            txt = parts[0] + 'android:layout_weight="24.0"' + parts[1] + 'android:layout_weight="56.0"' + parts[2]
            with open(startup_new, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(txt)
            print("[OK] Provision logo: đã cân lại weight trong layout/startup_layout_new.xml")

    for layout_name in ("startup_layout.xml", "complete_layout.xml", "startup_layout_flip.xml"):
        lp = os.path.join(res_dir, "layout", layout_name)
        if os.path.isfile(lp):
            with open(lp, "r", encoding="utf-8") as fh:
                txt = fh.read()
            new_txt, n = re.subn(
                r'(<(?:Space|View)\s+android:id="@id/space_top"[\s\S]*?app:layout_constraintHeight_percent=")0\.4(")',
                r'\g<1>0.24\g<2>',
                txt,
                count=1,
            )
            if n > 0:
                with open(lp, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new_txt)
                print(f"[OK] Provision logo: đã cân lại space_top trong layout/{layout_name}")

    sub_layout = os.path.join(res_dir, "layout", "sub_screen_layout.xml")
    if os.path.isfile(sub_layout):
        with open(sub_layout, "r", encoding="utf-8") as fh:
            txt = fh.read()
        new_txt, n = re.subn(
            r'(<ImageView\s+android:id="@id/logo_image"\s+android:layout_width=")143\.0dp("\s+android:layout_height=")23\.0dp(")',
            r'\g<1>120.0dp\g<2>120.0dp\g<3>',
            txt,
            count=1,
        )
        if n > 0:
            with open(sub_layout, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new_txt)
            print("[OK] Provision logo: đã cập nhật kích thước logo trong layout/sub_screen_layout.xml")

    print(f"[OK] Provision logo done: đã thay {replaced_drawables} tài nguyên logo.")


# ---------------------------------------------------------------------------
# Joyose.apk export / decompile / Cách 1 ForceMaxFps patch / recompile / restore
# ---------------------------------------------------------------------------

_JOYOSE_FORCE_MAX_FPS_DESC = "Lcom/xiaomi/joyose/utils/ForceMaxFps;"
_JOYOSE_PATCH_MARKER = "# ur_joyose_max_fps"


def _find_joyose_apk(project_dir: str) -> str | None:
    """Locate ``Joyose.apk`` across standard HyperOS/MIUI unpacked partitions."""
    partition_roots = []
    for part in ("system_ext", "product", "system", "mi_ext"):
        for root in (
            os.path.join(project_dir, part, part),
            os.path.join(project_dir, part),
        ):
            if os.path.isdir(root) and root not in partition_roots:
                partition_roots.append(root)

    for root in partition_roots:
        apk_candidates = sorted(glob.glob(os.path.join(root, "**", "Joyose.apk"), recursive=True))
        if apk_candidates:
            return apk_candidates[0]
    return None


def export_and_decompile_joyose(project_dir: str, work_dir: str = None) -> bool:
    """Export Joyose.apk from unpacked partitions and decompile it via APKEditor.jar."""
    JOYOSE_APK_NAME = "Joyose.apk"
    JOYOSE_APK_SRC_DIR_NAME = "Joyose_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir)

    print("\n[INFO] Đang export + decompile Joyose.apk...")

    dest_dir = work_dir or project_dir
    src_apk = _find_joyose_apk(project_dir)
    if src_apk is None:
        print(f"\n[WARN] Không tìm thấy {JOYOSE_APK_NAME} trong system_ext/product/system/mi_ext")
        return False

    dest_apk = os.path.join(dest_dir, JOYOSE_APK_NAME)
    dest_apk_src = os.path.join(dest_dir, JOYOSE_APK_SRC_DIR_NAME)
    apk_editor_src = os.path.join(cwd_path, "bin", "apktool", APK_EDITOR_JAR_NAME)
    apk_editor_dst = os.path.join(dest_dir, APK_EDITOR_JAR_NAME)

    print(f"\n[OK] Tìm thấy {JOYOSE_APK_NAME}: {src_apk}")

    try:
        if os.path.exists(dest_apk):
            os.remove(dest_apk)
        shutil.copy2(src_apk, dest_apk)
        print(f"\n[OK] Đã xuất {JOYOSE_APK_NAME} -> {dest_apk}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi xuất {JOYOSE_APK_NAME}: {exc}")
        return False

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
        print(f"\n[OK] Đang decompile {JOYOSE_APK_NAME} -> {dest_apk_src} ...")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=dest_dir)

        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            if err:
                print(f"\n[ERROR] Lỗi khi decompile {JOYOSE_APK_NAME}: {err}")
            else:
                print(f"\n[ERROR] Lỗi khi decompile {JOYOSE_APK_NAME} (exit code {result.returncode})")
            return False

        if os.path.isdir(dest_apk_src):
            print(f"\n[OK] Đã decompile xong {JOYOSE_APK_NAME}")
            return True
        print(f"\n[WARN] Lệnh decompile đã chạy nhưng không tạo thư mục {dest_apk_src}")
        return False
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi decompile {JOYOSE_APK_NAME}: {exc}")
        return False


def recompile_joyose_apk(work_dir: str, project_dir: str = None) -> bool:
    """Rebuild Joyose.apk from Joyose_apk_src via APKEditor.jar."""
    JOYOSE_APK_NAME = "Joyose.apk"
    JOYOSE_APK_SRC_DIR_NAME = "Joyose_apk_src"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    APK_EDITOR_FRAMEWORK_VERSION = read_sdk(project_dir or work_dir)

    print("\n[INFO] Đang recompile Joyose.apk...")

    apk_src_dir = os.path.join(work_dir, JOYOSE_APK_SRC_DIR_NAME)
    output_apk = os.path.join(work_dir, JOYOSE_APK_NAME)

    apk_editor_jar = os.path.join(work_dir, APK_EDITOR_JAR_NAME)
    if not os.path.isfile(apk_editor_jar):
        apk_editor_jar = os.path.join(cwd_path, "bin", "apktool", APK_EDITOR_JAR_NAME)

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
        print(f"\n[INFO] Đang build lại {JOYOSE_APK_NAME} từ {JOYOSE_APK_SRC_DIR_NAME}...")
        result = _run_apkeditor_build_with_redivision(
            cmd, JOYOSE_APK_NAME, apk_src_dir, output_apk, work_dir
        )
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            print(f"\n[ERROR] Lỗi khi build lại {JOYOSE_APK_NAME}: {err or f'exit code {result.returncode}'}")
            return False

        if not os.path.isfile(output_apk):
            print("\n[ERROR] Build lại Joyose thất bại: không tạo được file output")
            return False

        print(f"\n[OK] Build lại thành công -> {output_apk}")
        shutil.rmtree(apk_src_dir, ignore_errors=True)
        return True
    except subprocess.CalledProcessError as exc:
        err = (exc.stderr or exc.stdout or "").strip()
        if err:
            print(f"\n[ERROR] Lỗi khi build lại {JOYOSE_APK_NAME}: {err}")
        else:
            print(f"\n[ERROR] Lỗi khi build lại {JOYOSE_APK_NAME} (exit code {exc.returncode})")
        return False
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi build lại {JOYOSE_APK_NAME}: {exc}")
        return False


def restore_recompiled_joyose_to_project(project_dir: str, work_dir: str) -> bool:
    """Move rebuilt Joyose.apk back to its original partition path."""
    JOYOSE_APK_NAME = "Joyose.apk"
    APK_EDITOR_JAR_NAME = "APKEditor.jar"

    rebuilt_apk = os.path.join(work_dir, JOYOSE_APK_NAME)
    apk_editor_in_workdir = os.path.join(work_dir, APK_EDITOR_JAR_NAME)

    if not os.path.isfile(rebuilt_apk):
        print(f"\n[ERROR] Không tìm thấy APK đã build lại tại {rebuilt_apk}")
        return False

    target_apk = _find_joyose_apk(project_dir)
    if target_apk is None:
        print(f"\n[ERROR] Không tìm thấy đích {JOYOSE_APK_NAME} để ghi đè")
        return False

    try:
        if os.path.exists(target_apk):
            try:
                os.remove(target_apk)
            except Exception:
                pass
        shutil.move(rebuilt_apk, target_apk)
        print(f"\n[OK] Đã di chuyển {JOYOSE_APK_NAME} mới build -> {target_apk}")

        if os.path.exists(apk_editor_in_workdir):
            try:
                os.remove(apk_editor_in_workdir)
            except Exception:
                pass
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi khôi phục {JOYOSE_APK_NAME}: {exc}")
        return False


def _stage_joyose_force_max_fps(apk_src_dir: str) -> bool:
    """Copy ``bin/maxfps/ForceMaxFps.smali`` into Joyose as ``Lcom/xiaomi/joyose/utils/ForceMaxFps;``."""
    src_path = os.path.join(cwd_path, "bin", "maxfps", "ForceMaxFps.smali")
    if not os.path.isfile(src_path):
        print(f"\n[ERROR] Không tìm thấy ForceMaxFps.smali tại {src_path}")
        return False

    dest_path = os.path.join(
        apk_src_dir, "smali", "classes", "com", "xiaomi", "joyose", "utils", "ForceMaxFps.smali"
    )
    try:
        with open(src_path, "r", encoding="utf-8") as fh:
            content = fh.read()
        content = content.replace("Lcom/miui/powerkeeper/utils/ForceMaxFps;", _JOYOSE_FORCE_MAX_FPS_DESC)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        print(f"[OK] Đã stage ForceMaxFps.smali (Joyose) -> {dest_path}")
        return True
    except Exception as exc:
        print(f"[ERROR] Lỗi khi stage ForceMaxFps.smali cho Joyose: {exc}")
        return False


def _find_smali_containing(apk_src_dir: str, required_substrings: tuple[str, ...]) -> str | None:
    """Find the first ``.smali`` file under ``apk_src_dir/smali`` containing all ``required_substrings``."""
    smali_root = os.path.join(apk_src_dir, "smali")
    if not os.path.isdir(smali_root):
        return None
    for dirpath, dirnames, filenames in os.walk(smali_root):
        dirnames.sort()
        # Skip third-party library packages for speed
        rel = os.path.relpath(dirpath, smali_root).replace("\\", "/")
        parts = rel.split("/")
        if len(parts) >= 2 and parts[1] in ("androidx", "kotlin", "kotlinx", "okhttp3", "okio"):
            dirnames[:] = []
            continue
        for fname in sorted(filenames):
            if not fname.endswith(".smali"):
                continue
            fpath = os.path.join(dirpath, fname)
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
            except OSError:
                continue
            if all(sub in text for sub in required_substrings):
                return fpath
    return None


def _parse_smali_param_types(method_header: str) -> list[str]:
    """Extract ordered JVM type descriptors from a ``.method`` header's ``(...)`` parameter list."""
    m = re.search(r"\(([^)]*)\)", method_header)
    if not m:
        return []
    sig = m.group(1)
    types: list[str] = []
    i = 0
    n = len(sig)
    while i < n:
        start = i
        while i < n and sig[i] == "[":
            i += 1
        if i >= n:
            break
        if sig[i] == "L":
            semi = sig.find(";", i)
            if semi == -1:
                break
            i = semi + 1
        else:
            i += 1
        types.append(sig[start:i])
    return types


def _find_context_param_reg(method_header: str) -> str | None:
    """Return the smali ``pN`` register name holding ``Landroid/content/Context;`` in ``method_header``."""
    is_static = bool(re.search(r"\bstatic\b", method_header))
    reg_idx = 0 if is_static else 1
    for t in _parse_smali_param_types(method_header):
        if t == "Landroid/content/Context;":
            return f"p{reg_idx}"
        reg_idx += 2 if t in ("J", "D") else 1
    return None


def _inject_joyose_guard_into_method(method_block: str, guard_snippet: str) -> tuple[str, bool]:
    """Insert ``guard_snippet`` right after ``.locals`` / ``.registers`` in ``method_block``.

    Bumps ``.locals 0`` -> ``.locals 1`` when needed so ``v0`` is always valid.
    Idempotent via ``_JOYOSE_PATCH_MARKER`` / ``ForceMaxFps;->isForceMaxFps``.
    """
    if _JOYOSE_PATCH_MARKER in method_block or "ForceMaxFps;->isForceMaxFps" in method_block:
        return method_block, False

    decl = re.search(r"([ \t]*\.(?:locals|registers)[ \t]+)(\d+)([ \t]*\r?\n)", method_block)
    if not decl:
        return method_block, False

    prefix, count_str, nl = decl.group(1), decl.group(2), decl.group(3)
    count = int(count_str)
    if ".locals" in prefix and count < 1:
        count = 1
    updated_decl = f"{prefix}{count}{nl}"
    patched = (
        method_block[: decl.start()]
        + updated_decl
        + "\n"
        + guard_snippet
        + "\n"
        + method_block[decl.end() :]
    )
    return patched, True


def _patch_joyose_midf_utils(apk_src_dir: str) -> int:
    """Guard ``MiDFUtils`` (/data/system/mcd/df writers) with ``ForceMaxFps.isForceMaxFps``.

    Locates ``MiDFUtils`` dynamically by ``SmartPhoneTag_MiDFUtils`` + ``/data/system/mcd/df``
    (``utils/u.smali`` on A15, ``utils/w.smali`` on A16) and patches both static writers:
      * ``(Landroid/content/Context;Ljava/lang/String;FI)V``
      * ``(Landroid/content/Context;Ljava/lang/String;II)V``
    When ForceMaxFps is active and ``p1`` (packageName) is non-null, clears ``p1`` to ``null``
    so the method executes its built-in reset branch (writing ``""`` to ``/data/system/mcd/df``,
    running ``chmod 0666``, and skipping Qsync/ExecCmdByDF/DisplayRefreshRateUtil throttling).
    """
    target_file = _find_smali_containing(apk_src_dir, ("SmartPhoneTag_MiDFUtils", "/data/system/mcd/df"))
    if not target_file:
        print("[WARN] Joyose max_fps: không tìm thấy MiDFUtils (/data/system/mcd/df)")
        return 0

    with open(target_file, "r", encoding="utf-8", errors="ignore") as fh:
        content = fh.read()

    guard = (
        f"    {_JOYOSE_PATCH_MARKER}\n"
        "    if-eqz p1, :cond_ur_maxfps_skip\n"
        "    move-object/from16 v0, p0\n"
        f"    invoke-static {{v0}}, {_JOYOSE_FORCE_MAX_FPS_DESC}->isForceMaxFps(Landroid/content/Context;)Z\n"
        "    move-result v0\n"
        "    if-eqz v0, :cond_ur_maxfps_skip\n"
        "    const/4 v0, 0x0\n"
        "    move-object/from16 p1, v0\n"
        "    :cond_ur_maxfps_skip"
    )

    # On A17 Joyose, MiDFUtils extracted writing "/data/system/mcd/df" into a private static
    # helper method (e.g. w;->g(Ljava/lang/String;)V) called by both h(..., FI)V and i(..., II)V.
    cls_match = re.search(r"^\.class[^\n]*\s(L[^;\s]+;)", content, re.MULTILINE)
    cls_desc = cls_match.group(1) if cls_match else ""
    df_helper_calls: list[str] = []
    if cls_desc:
        helper_pat = re.compile(
            r"\.method[ \t]+[^\n]*\bstatic[ \t]+(\w+)\(Ljava/lang/String;\)V\b.*?\.end method",
            re.DOTALL,
        )
        for hm in helper_pat.finditer(content):
            if "/data/system/mcd/df" in hm.group(0):
                df_helper_calls.append(f"{cls_desc}->{hm.group(1)}(Ljava/lang/String;)V")

    method_pat = re.compile(
        r"(\.method[ \t]+public[ \t]+static[ \t]+\w+\(Landroid/content/Context;Ljava/lang/String;[FI]I\)V\b.*?\.end method)",
        re.DOTALL,
    )
    patched_count = 0

    def _repl(match: re.Match) -> str:
        nonlocal patched_count
        block = match.group(1)
        writes_df = ("/data/system/mcd/df" in block) or any(call in block for call in df_helper_calls)
        if not writes_df:
            return block
        new_block, changed = _inject_joyose_guard_into_method(block, guard)
        if changed:
            patched_count += 1
        return new_block

    updated = method_pat.sub(_repl, content)
    if patched_count > 0:
        with open(target_file, "w", encoding="utf-8", newline="") as fh:
            fh.write(updated)
        print(f"[OK] Joyose max_fps: đã patch {patched_count} method MiDFUtils trong {os.path.basename(target_file)}")
    else:
        print(f"[OK] Joyose max_fps: MiDFUtils trong {os.path.basename(target_file)} đã được patch hoặc không thay đổi")
    return patched_count


def _patch_joyose_dfi_monitor(apk_src_dir: str) -> int:
    """Guard ``GameDFIMonitor`` (/data/system/mcd/dfi writer) with ``ForceMaxFps.isForceMaxFps``.

    Locates ``GameDFIMonitor`` dynamically by ``/data/system/mcd/dfi`` (``q0/h.smali`` on A15,
    ``s0/h.smali`` on A16) and clears ``p2`` (packageName) to ``null`` when ForceMaxFps is ON,
    causing the method to write ``""`` to ``/data/system/mcd/dfi``.
    """
    target_file = _find_smali_containing(apk_src_dir, ("/data/system/mcd/dfi",))
    if not target_file:
        print("[WARN] Joyose max_fps: không tìm thấy GameDFIMonitor (/data/system/mcd/dfi)")
        return 0

    with open(target_file, "r", encoding="utf-8", errors="ignore") as fh:
        content = fh.read()

    guard = (
        f"    {_JOYOSE_PATCH_MARKER}\n"
        "    if-eqz p2, :cond_ur_maxfps_skip\n"
        "    move-object/from16 v0, p1\n"
        f"    invoke-static {{v0}}, {_JOYOSE_FORCE_MAX_FPS_DESC}->isForceMaxFps(Landroid/content/Context;)Z\n"
        "    move-result v0\n"
        "    if-eqz v0, :cond_ur_maxfps_skip\n"
        "    const/4 v0, 0x0\n"
        "    move-object/from16 p2, v0\n"
        "    :cond_ur_maxfps_skip"
    )

    method_pat = re.compile(
        r"(\.method[ \t]+public[ \t]+\w+\(Landroid/content/Context;Ljava/lang/String;I\)V\b.*?\.end method)",
        re.DOTALL,
    )
    patched_count = 0

    def _repl(match: re.Match) -> str:
        nonlocal patched_count
        block = match.group(1)
        if "/data/system/mcd/dfi" not in block:
            return block
        new_block, changed = _inject_joyose_guard_into_method(block, guard)
        if changed:
            patched_count += 1
        return new_block

    updated = method_pat.sub(_repl, content)
    if patched_count > 0:
        with open(target_file, "w", encoding="utf-8", newline="") as fh:
            fh.write(updated)
        print(f"[OK] Joyose max_fps: đã patch {patched_count} method GameDFIMonitor trong {os.path.basename(target_file)}")
    return patched_count


def _patch_joyose_mtk_target_fps(apk_src_dir: str) -> int:
    """Guard MTK FPSGO target-FPS throttling (``fstb_fps_list`` / perflock) with ``ForceMaxFps``."""
    target_file = _find_smali_containing(apk_src_dir, ("fstb_fps_list",))
    if not target_file:
        print("[WARN] Joyose max_fps: không tìm thấy MtkTargetFps (fstb_fps_list)")
        return 0

    with open(target_file, "r", encoding="utf-8", errors="ignore") as fh:
        content = fh.read()

    guard = (
        f"    {_JOYOSE_PATCH_MARKER}\n"
        "    move-object/from16 v0, p0\n"
        f"    invoke-static {{v0}}, {_JOYOSE_FORCE_MAX_FPS_DESC}->isForceMaxFps(Landroid/content/Context;)Z\n"
        "    move-result v0\n"
        "    if-eqz v0, :cond_ur_maxfps_skip\n"
        "    return-void\n"
        "    :cond_ur_maxfps_skip"
    )

    method_pat = re.compile(
        r"(\.method[ \t]+public[ \t]+static[ \t]+\w+\(Landroid/content/Context;Ljava/lang/String;II\)V\b.*?\.end method)",
        re.DOTALL,
    )
    patched_count = 0

    def _repl(match: re.Match) -> str:
        nonlocal patched_count
        block = match.group(1)
        new_block, changed = _inject_joyose_guard_into_method(block, guard)
        if changed:
            patched_count += 1
        return new_block

    updated = method_pat.sub(_repl, content)
    if patched_count > 0:
        with open(target_file, "w", encoding="utf-8", newline="") as fh:
            fh.write(updated)
        print(f"[OK] Joyose max_fps: đã patch {patched_count} method MtkTargetFps trong {os.path.basename(target_file)}")
    return patched_count


def _patch_joyose_override_game_freshrate(apk_src_dir: str) -> int:
    """Guard ``OVERRIDE_GAME_FRESHRATE`` broadcast sender in ``DisplayRefreshRateUtil`` with ``ForceMaxFps``."""
    target_file = _find_smali_containing(apk_src_dir, ("com.xiaomi.joyose.OVERRIDE_GAME_FRESHRATE",))
    if not target_file:
        print("[WARN] Joyose max_fps: không tìm thấy DisplayRefreshRateUtil (OVERRIDE_GAME_FRESHRATE)")
        return 0

    with open(target_file, "r", encoding="utf-8", errors="ignore") as fh:
        content = fh.read()

    method_pat = re.compile(r"(\.method[^\n]*\n.*?\.end method)", re.DOTALL)
    patched_count = 0

    def _repl(match: re.Match) -> str:
        nonlocal patched_count
        block = match.group(1)
        if "com.xiaomi.joyose.OVERRIDE_GAME_FRESHRATE" not in block:
            return block
        header = block.splitlines()[0]
        ctx_reg = _find_context_param_reg(header)
        if ctx_reg is None:
            return block
        guard = (
            f"    {_JOYOSE_PATCH_MARKER}\n"
            f"    move-object/from16 v0, {ctx_reg}\n"
            f"    invoke-static {{v0}}, {_JOYOSE_FORCE_MAX_FPS_DESC}->isForceMaxFps(Landroid/content/Context;)Z\n"
            "    move-result v0\n"
            "    if-eqz v0, :cond_ur_maxfps_skip\n"
            "    return-void\n"
            "    :cond_ur_maxfps_skip"
        )
        new_block, changed = _inject_joyose_guard_into_method(block, guard)
        if changed:
            patched_count += 1
        return new_block

    updated = method_pat.sub(_repl, content)
    if patched_count > 0:
        with open(target_file, "w", encoding="utf-8", newline="") as fh:
            fh.write(updated)
        print(
            f"[OK] Joyose max_fps: đã patch {patched_count} method OVERRIDE_GAME_FRESHRATE trong {os.path.basename(target_file)}"
        )
    return patched_count


def _handle_max_fps_joyose(work_dir: str, settings=None) -> None:
    """Apply Cách 1 ForceMaxFps guard to decompiled ``Joyose_apk_src`` (A15/A16/future).

    Preserves Game Turbo, perflocks, touch boost, and CloudConfig while preventing
    Joyose from throttling game FPS via ``/data/system/mcd/df``, ``/data/system/mcd/dfi``,
    MTK ``fstb_fps_list``, and ``OVERRIDE_GAME_FRESHRATE`` whenever ``force_max_fps`` is ON.
    """
    apk_src_dir = os.path.join(work_dir, "Joyose_apk_src")
    if not os.path.isdir(apk_src_dir):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir}. Hãy chạy export + decompile Joyose trước")
        return

    if not _stage_joyose_force_max_fps(apk_src_dir):
        return

    midf_cnt = _patch_joyose_midf_utils(apk_src_dir)
    dfi_cnt = _patch_joyose_dfi_monitor(apk_src_dir)
    mtk_cnt = _patch_joyose_mtk_target_fps(apk_src_dir)
    ovr_cnt = _patch_joyose_override_game_freshrate(apk_src_dir)
    print(
        f"[OK] Joyose max_fps done: MiDF={midf_cnt}, DFI={dfi_cnt}, "
        f"MTK={mtk_cnt}, OverrideRefresh={ovr_cnt}"
    )


# ---------------------------------------------------------------------------
# MIUIContactsT.apk & MiuiMms.apk Frosted Glass & Transparency (A15/A16/A17)
# ---------------------------------------------------------------------------

def _find_product_priv_apk(
    project_dir: str,
    primary_rel_parts: tuple[str, ...],
    apk_names: tuple[str, ...],
) -> str | None:
    """Locate a priv-app APK prioritizing ``product/priv-app/...`` then other partitions."""
    for base in (
        os.path.join(project_dir, "product", "product"),
        os.path.join(project_dir, "product"),
    ):
        cand = os.path.join(base, *primary_rel_parts)
        if os.path.isfile(cand):
            return cand

    partition_roots: list[str] = []
    for part in ("product", "system_ext", "system", "mi_ext"):
        for root in (
            os.path.join(project_dir, part, part),
            os.path.join(project_dir, part),
        ):
            if os.path.isdir(root) and root not in partition_roots:
                partition_roots.append(root)

    for apk_name in apk_names:
        for root in partition_roots:
            matches = sorted(glob.glob(os.path.join(root, "**", apk_name), recursive=True))
            if matches:
                return matches[0]
    return None


def _find_contacts_apk(project_dir: str) -> str | None:
    """Locate ``MIUIContactsT.apk`` (default ``product/priv-app/MIUIContactsT/MIUIContactsT.apk``)."""
    return _find_product_priv_apk(
        project_dir,
        ("priv-app", "MIUIContactsT", "MIUIContactsT.apk"),
        ("MIUIContactsT.apk", "MIUIContacts.apk"),
    )


def _find_mms_apk(project_dir: str) -> str | None:
    """Locate ``MiuiMms.apk`` (default ``product/priv-app/MiuiMms/MiuiMms.apk``)."""
    return _find_product_priv_apk(
        project_dir,
        ("priv-app", "MiuiMms", "MiuiMms.apk"),
        ("MiuiMms.apk", "MiuiMmsT.apk", "Mms.apk"),
    )


def _find_systemui_plugin_apk(project_dir: str) -> str | None:
    """Locate ``MIUISystemUIPlugin.apk`` (default ``product/app/MIUISystemUIPlugin/MIUISystemUIPlugin.apk``)."""
    return _find_product_priv_apk(
        project_dir,
        ("app", "MIUISystemUIPlugin", "MIUISystemUIPlugin.apk"),
        ("MIUISystemUIPlugin.apk", "MiuiSystemUIPlugin.apk"),
    )


def _export_and_decompile_generic_apk(
    project_dir: str,
    apk_name: str,
    src_dir_name: str,
    finder_fn,
    work_dir: str | None = None,
) -> bool:
    """Export an APK from unpacked partitions and decompile via ``APKEditor.jar``."""
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    framework_ver = read_sdk(project_dir)

    print(f"\n[INFO] Đang export + decompile {apk_name}...")
    dest_dir = work_dir or project_dir
    src_apk = finder_fn(project_dir)
    if src_apk is None:
        print(f"\n[WARN] Không tìm thấy {apk_name} trong product/system_ext/system/mi_ext")
        return False

    dest_apk = os.path.join(dest_dir, apk_name)
    dest_apk_src = os.path.join(dest_dir, src_dir_name)
    apk_editor_src = os.path.join(cwd_path, "bin", "apktool", APK_EDITOR_JAR_NAME)
    apk_editor_dst = os.path.join(dest_dir, APK_EDITOR_JAR_NAME)

    print(f"\n[OK] Tìm thấy {apk_name}: {src_apk}")
    try:
        if os.path.exists(dest_apk):
            os.remove(dest_apk)
        shutil.copy2(src_apk, dest_apk)
        print(f"\n[OK] Đã xuất {apk_name} -> {dest_apk}")
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi xuất {apk_name}: {exc}")
        return False

    if not os.path.isfile(apk_editor_src):
        print(f"\n[ERROR] Không tìm thấy {APK_EDITOR_JAR_NAME} tại {apk_editor_src}")
        return False

    try:
        if os.path.exists(apk_editor_dst):
            os.remove(apk_editor_dst)
        shutil.copy2(apk_editor_src, apk_editor_dst)
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi copy {APK_EDITOR_JAR_NAME}: {exc}")
        return False

    try:
        if os.path.exists(dest_apk_src):
            shutil.rmtree(dest_apk_src)
        cmd = [
            "java",
            "-jar",
            apk_editor_dst,
            "d",
            "-framework-version",
            str(framework_ver),
            "-i",
            dest_apk,
            "-o",
            dest_apk_src,
        ]
        print(f"\n[OK] Đang decompile {apk_name} -> {dest_apk_src} ...")
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=dest_dir)
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            print(f"\n[ERROR] Lỗi khi decompile {apk_name}: {err or f'exit code {result.returncode}'}")
            return False
        if os.path.isdir(dest_apk_src):
            print(f"\n[OK] Đã decompile xong {apk_name}")
            return True
        print(f"\n[WARN] Lệnh decompile đã chạy nhưng không tạo thư mục {dest_apk_src}")
        return False
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi decompile {apk_name}: {exc}")
        return False


def _recompile_generic_apk(
    work_dir: str,
    apk_name: str,
    src_dir_name: str,
    project_dir: str | None = None,
) -> bool:
    """Rebuild an APK from its decompiled directory via ``APKEditor.jar``."""
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    framework_ver = read_sdk(project_dir or work_dir)
    apk_src_dir = os.path.join(work_dir, src_dir_name)
    output_apk = os.path.join(work_dir, apk_name)
    apk_editor_jar = os.path.join(work_dir, APK_EDITOR_JAR_NAME)
    if not os.path.isfile(apk_editor_jar):
        apk_editor_jar = os.path.join(cwd_path, "bin", "apktool", APK_EDITOR_JAR_NAME)

    print(f"\n[INFO] Đang recompile {apk_name}...")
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
            str(framework_ver),
            "-i",
            apk_src_dir,
            "-o",
            output_apk,
        ]
        result = _run_apkeditor_build_with_redivision(
            cmd, apk_name, apk_src_dir, output_apk, work_dir
        )
        if result.returncode != 0:
            err = (result.stderr or result.stdout or "").strip()
            print(f"\n[ERROR] Lỗi khi build lại {apk_name}: {err or f'exit code {result.returncode}'}")
            return False
        if not os.path.isfile(output_apk):
            print(f"\n[ERROR] Build lại {apk_name} thất bại: không tạo được file output")
            return False
        print(f"\n[OK] Build lại thành công -> {output_apk}")
        shutil.rmtree(apk_src_dir, ignore_errors=True)
        return True
    except subprocess.CalledProcessError as exc:
        err = (exc.stderr or exc.stdout or "").strip()
        print(f"\n[ERROR] Lỗi khi build lại {apk_name}: {err or f'exit code {exc.returncode}'}")
        return False
    except FileNotFoundError:
        print(f"\n[ERROR] Không tìm thấy Java để chạy {APK_EDITOR_JAR_NAME}")
        return False
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi build lại {apk_name}: {exc}")
        return False


def _restore_generic_apk_to_project(
    project_dir: str,
    work_dir: str,
    apk_name: str,
    finder_fn,
) -> bool:
    """Move rebuilt APK back to its original partition path and remove stale ``oat/``."""
    APK_EDITOR_JAR_NAME = "APKEditor.jar"
    rebuilt_apk = os.path.join(work_dir, apk_name)
    apk_editor_in_workdir = os.path.join(work_dir, APK_EDITOR_JAR_NAME)

    if not os.path.isfile(rebuilt_apk):
        print(f"\n[ERROR] Không tìm thấy APK đã build lại tại {rebuilt_apk}")
        return False
    target_apk = finder_fn(project_dir)
    if target_apk is None:
        print(f"\n[ERROR] Không tìm thấy đích {apk_name} để ghi đè")
        return False

    try:
        if os.path.exists(target_apk):
            try:
                os.remove(target_apk)
            except OSError:
                pass
        shutil.move(rebuilt_apk, target_apk)
        print(f"\n[OK] Đã di chuyển {apk_name} mới build -> {target_apk}")

        oat_dir = os.path.join(os.path.dirname(target_apk), "oat")
        if os.path.isdir(oat_dir):
            shutil.rmtree(oat_dir, ignore_errors=True)
            print(f"\n[OK] Đã xóa oat/ cũ -> {oat_dir}")

        if os.path.exists(apk_editor_in_workdir):
            try:
                os.remove(apk_editor_in_workdir)
            except OSError:
                pass
        return True
    except Exception as exc:
        print(f"\n[ERROR] Lỗi khi khôi phục {apk_name}: {exc}")
        return False


def export_and_decompile_contacts(project_dir: str, work_dir: str = None) -> bool:
    return _export_and_decompile_generic_apk(
        project_dir, "MIUIContactsT.apk", "MIUIContactsT_apk_src", _find_contacts_apk, work_dir
    )


def recompile_contacts_apk(work_dir: str, project_dir: str = None) -> bool:
    return _recompile_generic_apk(work_dir, "MIUIContactsT.apk", "MIUIContactsT_apk_src", project_dir)


def restore_recompiled_contacts_to_project(project_dir: str, work_dir: str) -> bool:
    return _restore_generic_apk_to_project(project_dir, work_dir, "MIUIContactsT.apk", _find_contacts_apk)


def export_and_decompile_mms(project_dir: str, work_dir: str = None) -> bool:
    return _export_and_decompile_generic_apk(
        project_dir, "MiuiMms.apk", "MiuiMms_apk_src", _find_mms_apk, work_dir
    )


def recompile_mms_apk(work_dir: str, project_dir: str = None) -> bool:
    return _recompile_generic_apk(work_dir, "MiuiMms.apk", "MiuiMms_apk_src", project_dir)


def restore_recompiled_mms_to_project(project_dir: str, work_dir: str) -> bool:
    return _restore_generic_apk_to_project(project_dir, work_dir, "MiuiMms.apk", _find_mms_apk)


def export_and_decompile_systemui_plugin(project_dir: str, work_dir: str = None) -> bool:
    return _export_and_decompile_generic_apk(
        project_dir,
        "MIUISystemUIPlugin.apk",
        "MIUISystemUIPlugin_apk_src",
        _find_systemui_plugin_apk,
        work_dir,
    )


def recompile_systemui_plugin_apk(work_dir: str, project_dir: str = None) -> bool:
    return _recompile_generic_apk(
        work_dir,
        "MIUISystemUIPlugin.apk",
        "MIUISystemUIPlugin_apk_src",
        project_dir,
    )


def restore_recompiled_systemui_plugin_to_project(project_dir: str, work_dir: str) -> bool:
    return _restore_generic_apk_to_project(
        project_dir,
        work_dir,
        "MIUISystemUIPlugin.apk",
        _find_systemui_plugin_apk,
    )


def _resolve_glass_bundle(bundle_name: str) -> str | None:
    """Resolve ``bin/<bundle_name>`` directory across cwd / repo root / module root."""
    for base in (cwd_path, os.getcwd(), os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))):
        cand = os.path.join(base, "bin", bundle_name)
        if os.path.isdir(cand):
            return cand
    return None


def _patch_app_frosted_glass(
    work_dir: str,
    *,
    app_label: str,
    apk_src_dir_name: str,
    bundle_name: str,
    pkg_rel: str,
    helper_name: str,
    default_app_desc: str,
    pref_anchor_descs: tuple[str, ...],
    pref_activity_desc: str | None = None,
    hook_bottom_nav: bool = False,
) -> None:
    """Stage ``*GlassHelper*.smali`` and apply A15/A16/A17-safe glass hooks (unobfuscated & R8).

    Hooks:
      1. Application ``onCreate()V`` -> ``<Helper>.init(this)``
      2. Preference ``FrameDecoration`` & ``CardItemDecoration`` ``Paint.setColor(I)V``
         -> ``<Helper>.adjustCardColor(I)I`` (supports both unobfuscated & R8-renamed classes)
      3. ``BaseDecoration`` ``Canvas.saveLayerAlpha(RectF, 0xff)``
         -> ``<Helper>.getLayerCardAlpha()I``
      4. ``ActionBarContainer.onDraw(Canvas)V`` -> early return when glass enabled
      5. (Optional) ``BottomNavigationView`` (``setEnableBlur``, ``setBackgroundVisible``, ``onDraw``)
    """
    import re as _re

    helper_desc = f"L{pkg_rel}/{helper_name};"
    helper_files = tuple(
        [f"{helper_name}.smali"] + [f"{helper_name}${i}.smali" for i in range(1, 5)]
    )

    print(f"\n[INFO] Đang cài đặt nền kính mờ & độ trong suốt cho {app_label}...")
    bundle_root = _resolve_glass_bundle(bundle_name)
    if bundle_root is None:
        print(f"\n[ERROR] Không tìm thấy thư mục bin/{bundle_name} - hủy patch")
        return

    src_smali_dir = os.path.join(bundle_root, "smali", *pkg_rel.split("/"))
    if not all(os.path.isfile(os.path.join(src_smali_dir, fn)) for fn in helper_files):
        print(f"\n[ERROR] Thiếu file {helper_name}*.smali trong bin/{bundle_name} - hủy patch")
        return

    apk_src_dir = os.path.join(work_dir, apk_src_dir_name)
    smali_root = os.path.join(apk_src_dir, "smali")
    if not os.path.isdir(apk_src_dir) or not os.path.isdir(smali_root):
        print(f"\n[ERROR] Không tìm thấy thư mục source {apk_src_dir}. Hãy chạy export + decompile trước")
        return

    # 1. Discover classes* dex dirs, remove stale helpers, copy into highest classes*
    dex_dirs: list[tuple[int, str, str]] = []
    pkg_parts = pkg_rel.split("/")
    for entry in os.listdir(smali_root):
        full = os.path.join(smali_root, entry)
        if not os.path.isdir(full) or not entry.startswith("classes"):
            continue
        pkg_dir = os.path.join(full, *pkg_parts)
        if os.path.isdir(pkg_dir):
            for fn in helper_files:
                stale = os.path.join(pkg_dir, fn)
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
    target_pkg_dir = os.path.join(target_dex_root, *pkg_parts)
    os.makedirs(target_pkg_dir, exist_ok=True)
    for fn in helper_files:
        shutil.copy2(os.path.join(src_smali_dir, fn), os.path.join(target_pkg_dir, fn))
    print(f"\n[OK] Đã chép {len(helper_files)} file {helper_name}*.smali -> {target_dex_name}")

    def _find_desc_smali(desc: str) -> tuple[str | None, str | None]:
        rel_parts = desc.strip("L;").split("/")
        rel_parts[-1] = rel_parts[-1] + ".smali"
        for _, _dex_name, dex_root in dex_dirs:
            cand = os.path.join(dex_root, *rel_parts)
            if os.path.isfile(cand):
                return cand, dex_root
        return None, None

    # 2. Hook Application.onCreate()V (resolve from AndroidManifest.xml first)
    app_desc = default_app_desc
    manifest_path = os.path.join(apk_src_dir, "AndroidManifest.xml")
    if os.path.isfile(manifest_path):
        with open(manifest_path, "r", encoding="utf-8", errors="ignore") as fh:
            man_txt = fh.read()
        app_m = _re.search(r'<application\b[^>]*android:name="([^"]+)"', man_txt)
        if app_m:
            raw_name = app_m.group(1).strip()
            if raw_name and not raw_name.startswith("."):
                app_desc = "L" + raw_name.replace(".", "/") + ";"

    app_path, _ = _find_desc_smali(app_desc)
    if app_path is None and app_desc != default_app_desc:
        app_path, _ = _find_desc_smali(default_app_desc)
    if app_path:
        with open(app_path, "r", encoding="utf-8", errors="ignore") as fh:
            app_txt = fh.read()
        if f"{helper_desc}->init(" in app_txt:
            print(f"\n[SKIP] {os.path.basename(app_path)} đã được patch {bundle_name} trước đó")
        else:
            def _patch_app_oncreate(m: _re.Match) -> str:
                body = m.group(2)
                new_body, cnt = _re.subn(
                    r"(invoke-super\s+\{p0\},\s+L[^\s;]+;->onCreate\(\)V)",
                    rf"\1\n\n    invoke-static {{p0}}, {helper_desc}->init(Landroid/app/Application;)V",
                    body,
                    count=1,
                )
                return m.group(1) + new_body + m.group(3)

            app_new, n_app = _re.subn(
                r"(\.method\s+public(?:\s+final)?\s+onCreate\(\)V\b)([\s\S]*?)(\.end method)",
                _patch_app_oncreate,
                app_txt,
                count=1,
            )
            if n_app and f"{helper_desc}->init(" in app_new:
                with open(app_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(app_new)
                print(f"\n[OK] Đã hook {os.path.basename(app_path)}.onCreate() -> {helper_name}.init(this)")
            else:
                print(f"\n[WARN] Không tìm thấy invoke-super onCreate() trong {app_path}")
    else:
        print(f"\n[WARN] Không tìm thấy Application smali ({app_desc})")

    # 3. Discover Preference FrameDecoration, CardItemDecoration & BaseDecoration (unobfuscated + R8)
    paint_targets: list[str] = []
    base_targets: list[tuple[str, str]] = []  # (path, desc)
    seen_paint: set[str] = set()
    seen_base: set[str] = set()

    def _add_paint_target(p: str | None) -> None:
        if p and p not in seen_paint:
            seen_paint.add(p)
            paint_targets.append(p)

    def _add_base_target(p: str | None, desc: str | None) -> None:
        if p and desc and p not in seen_base:
            seen_base.add(p)
            base_targets.append((p, desc))

    # 3a. Unobfuscated standard MIUIX paths (Contacts A15/A16, etc.)
    for unobf_desc in (
        "Lmiuix/preference/PreferenceFragment$FrameDecoration;",
        "Lmiuix/recyclerview/card/CardItemDecoration;",
    ):
        p, _ = _find_desc_smali(unobf_desc)
        _add_paint_target(p)
    p_base_unobf, _ = _find_desc_smali("Lmiuix/recyclerview/card/base/BaseDecoration;")
    _add_base_target(p_base_unobf, "Lmiuix/recyclerview/card/base/BaseDecoration;")

    # 3b. Dynamic R8 inheritance trace from anchor fragments / preference activity
    anchors: list[str] = list(pref_anchor_descs)
    if pref_activity_desc:
        pa_path, _ = _find_desc_smali(pref_activity_desc)
        if pa_path:
            with open(pa_path, "r", encoding="utf-8", errors="ignore") as fh:
                pa_txt = fh.read()
            prefix = _re.escape(pref_activity_desc[:-1])
            for inn in sorted(set(_re.findall(prefix + r"\$[^;\s]+;", pa_txt))):
                if inn not in anchors:
                    anchors.append(inn)

    for anc in anchors:
        cur = anc
        for _ in range(8):
            cur_p, _ = _find_desc_smali(cur)
            if not cur_p:
                break
            with open(cur_p, "r", encoding="utf-8", errors="ignore") as fh:
                cur_txt = fh.read()
            sup_m = _re.search(r"^\.super\s+([^\s]+)", cur_txt, _re.MULTILINE)
            if not sup_m:
                break
            sup_desc = sup_m.group(1)
            if sup_desc.startswith("Landroidx/preference/"):
                # ``cur`` is PreferenceFragment (unobfuscated or R8)
                cur_prefix = _re.escape(cur[:-1])
                inners = sorted(set(_re.findall(cur_prefix + r"\$[^;\s]+;", cur_txt)))
                for inn in inners:
                    ip, _ = _find_desc_smali(inn)
                    if not ip:
                        continue
                    with open(ip, "r", encoding="utf-8", errors="ignore") as fh:
                        itxt = fh.read()
                    if "Landroid/graphics/Paint;->setColor(I)V" in itxt:
                        _add_paint_target(ip)
                        isup_m = _re.search(r"^\.super\s+([^\s]+)", itxt, _re.MULTILINE)
                        if isup_m:
                            b_desc = isup_m.group(1)
                            bp, bdex = _find_desc_smali(b_desc)
                            if bp:
                                _add_base_target(bp, b_desc)
                                # Also locate sibling subclasses of R8 BaseDecoration (e.g. CardItemDecoration)
                                if bdex and b_desc != "Lmiuix/recyclerview/card/base/BaseDecoration;":
                                    super_needle = f".super {b_desc}".encode("utf-8")
                                    b_top_pkg = b_desc.strip("L;").split("/")[0]
                                    search_roots = (
                                        [
                                            os.path.join(bdex, d)
                                            for d in os.listdir(bdex)
                                            if len(d) <= 2 and os.path.isdir(os.path.join(bdex, d))
                                        ]
                                        if len(b_top_pkg) <= 2
                                        else [bdex]
                                    )
                                    for sroot in search_roots:
                                        for r_dir, _, fnames in os.walk(sroot):
                                            for fn in fnames:
                                                if not fn.endswith(".smali"):
                                                    continue
                                                cand_p = os.path.join(r_dir, fn)
                                                if cand_p in seen_paint:
                                                    continue
                                                try:
                                                    with open(cand_p, "rb") as bf:
                                                        hdr = bf.read(256)
                                                    if super_needle in hdr:
                                                        with open(cand_p, "r", encoding="utf-8", errors="ignore") as tf:
                                                            cand_txt = tf.read()
                                                        if "Landroid/graphics/Paint;->setColor(I)V" in cand_txt:
                                                            _add_paint_target(cand_p)
                                                except OSError:
                                                    pass
                break
            if sup_desc.startswith("Ljava/"):
                break
            cur = sup_desc

    # 3c. Hook Paint.setColor(I)V on every discovered FrameDecoration / CardItemDecoration
    total_paint_hooks = 0
    for target_p in paint_targets:
        with open(target_p, "r", encoding="utf-8", errors="ignore") as fh:
            txt = fh.read()
        if f"{helper_desc}->adjustCardColor(I)I" in txt:
            continue
        pat_col = _re.compile(r"([ \t]*)invoke-virtual \{(\w+), (\w+)\}, Landroid/graphics/Paint;->setColor\(I\)V")

        def _repl_col(m: _re.Match) -> str:
            ind, paint_r, col_r = m.group(1), m.group(2), m.group(3)
            return (
                f"{ind}invoke-static {{{col_r}}}, {helper_desc}->adjustCardColor(I)I\n\n"
                f"{ind}move-result {col_r}\n\n"
                f"{ind}invoke-virtual {{{paint_r}, {col_r}}}, Landroid/graphics/Paint;->setColor(I)V"
            )

        new_txt, cnt = pat_col.subn(_repl_col, txt)
        if cnt:
            with open(target_p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new_txt)
            total_paint_hooks += cnt
            print(f"\n[OK] Đã hook {cnt} Paint.setColor -> {os.path.relpath(target_p, smali_root)}")

    # 3d. Hook BaseDecoration.saveLayerAlpha(RectF, 0xff) -> getLayerCardAlpha()
    total_layer_hooks = 0
    for base_p, _bdesc in base_targets:
        with open(base_p, "r", encoding="utf-8", errors="ignore") as fh:
            txt = fh.read()
        if f"{helper_desc}->getLayerCardAlpha()I" in txt:
            continue
        if "saveLayerAlpha(Landroid/graphics/RectF;I)I" not in txt:
            continue
        pat_sla = _re.compile(
            r"([ \t]*)const/16 (\w+), 0xff((?:\s*\r?\n(?:\s*\.line \d+)?)*\s*\r?\n[ \t]*invoke-virtual \{[^}]+, \2\}, Landroid/graphics/Canvas;->saveLayerAlpha\(Landroid/graphics/RectF;I\)I)"
        )

        def _repl_sla(m: _re.Match) -> str:
            ind, reg, tail = m.group(1), m.group(2), m.group(3)
            return (
                f"{ind}invoke-static {{}}, {helper_desc}->getLayerCardAlpha()I\n\n"
                f"{ind}move-result {reg}{tail}"
            )

        new_txt, cnt = pat_sla.subn(_repl_sla, txt)
        if cnt:
            with open(base_p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(new_txt)
            total_layer_hooks += cnt
            print(f"\n[OK] Đã hook saveLayerAlpha ({cnt}) -> {os.path.relpath(base_p, smali_root)}")

    # 4. Hook ActionBarContainer.onDraw(Canvas)V -> early return when glass enabled
    abc_p, _ = _find_desc_smali("Lmiuix/appcompat/internal/app/widget/ActionBarContainer;")
    if abc_p:
        with open(abc_p, "r", encoding="utf-8", errors="ignore") as fh:
            abc_txt = fh.read()
        if f"{helper_desc}->isEnabled()Z" in abc_txt:
            print(f"\n[SKIP] ActionBarContainer.onDraw() đã được patch {bundle_name} trước đó")
        else:
            pat_abc = _re.compile(
                r"(\.method public(?: final)? onDraw\(Landroid/graphics/Canvas;\)V\s*\r?\n\s*\.locals )(\d+)(\s*\r?\n)"
            )

            def _repl_abc(m: _re.Match) -> str:
                locs = max(1, int(m.group(2)))
                return (
                    f"{m.group(1)}{locs}{m.group(3)}\n"
                    f"    invoke-static {{}}, {helper_desc}->isEnabled()Z\n\n"
                    f"    move-result v0\n\n"
                    f"    if-eqz v0, :cond_ur_glass_abc\n\n"
                    f"    return-void\n\n"
                    f"    :cond_ur_glass_abc\n"
                )

            abc_new, n_abc = pat_abc.subn(_repl_abc, abc_txt, count=1)
            if n_abc:
                with open(abc_p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(abc_new)
                print(f"\n[OK] Đã hook ActionBarContainer.onDraw() ({app_label})")

    # 5. Optional: Hook BottomNavigationView (Contacts)
    if hook_bottom_nav:
        bnv_p, _ = _find_desc_smali("Lmiuix/navigator/bottomnavigation/BottomNavigationView;")
        if not bnv_p:
            bnv_p, _ = _find_desc_smali("Lmiuix/bottomnavigation/BottomNavigationView;")
        if bnv_p:
            with open(bnv_p, "r", encoding="utf-8", errors="ignore") as fh:
                bnv_txt = fh.read()
            if f"{helper_desc}->isEnabled()Z" in bnv_txt:
                print(f"\n[SKIP] BottomNavigationView đã được patch {bundle_name} trước đó")
            else:
                changed = False
                pat_blur = _re.compile(
                    r"(\.method public(?: final)? setEnableBlur\(Z\)V\s*\r?\n\s*\.locals )(\d+)(\s*\r?\n)"
                )

                def _repl_blur(m: _re.Match) -> str:
                    locs = max(1, int(m.group(2)))
                    return (
                        f"{m.group(1)}{locs}{m.group(3)}\n"
                        f"    invoke-static {{}}, {helper_desc}->isEnabled()Z\n\n"
                        f"    move-result v0\n\n"
                        f"    if-eqz v0, :cond_ur_glass_bnv_blur\n\n"
                        f"    const/4 p1, 0x0\n\n"
                        f"    :cond_ur_glass_bnv_blur\n"
                    )

                bnv_txt, n1 = pat_blur.subn(_repl_blur, bnv_txt, count=1)
                changed = changed or bool(n1)

                pat_bg = _re.compile(
                    r"(\.method public(?: final)? setBackgroundVisible\(Z\)V\s*\r?\n\s*\.locals )(\d+)(\s*\r?\n)"
                )

                def _repl_bg(m: _re.Match) -> str:
                    locs = max(1, int(m.group(2)))
                    return (
                        f"{m.group(1)}{locs}{m.group(3)}\n"
                        f"    invoke-static {{}}, {helper_desc}->isEnabled()Z\n\n"
                        f"    move-result v0\n\n"
                        f"    if-eqz v0, :cond_ur_glass_bnv_bg\n\n"
                        f"    const/4 v0, 0x0\n\n"
                        f"    invoke-virtual {{p0, v0}}, Landroid/view/View;->setBackgroundColor(I)V\n\n"
                        f"    return-void\n\n"
                        f"    :cond_ur_glass_bnv_bg\n"
                    )

                bnv_txt, n2 = pat_bg.subn(_repl_bg, bnv_txt, count=1)
                changed = changed or bool(n2)

                pat_draw = _re.compile(
                    r"(\.method (?:protected|public)(?: final)? onDraw\(Landroid/graphics/Canvas;\)V\s*\r?\n\s*\.locals \d+\s*\r?\n[\s\S]*?invoke-super \{p0, p1\}, Landroid/widget/FrameLayout;->onDraw\(Landroid/graphics/Canvas;\)V\s*\r?\n)"
                )
                draw_guard = (
                    f"    invoke-static {{}}, {helper_desc}->isEnabled()Z\n\n"
                    f"    move-result v0\n\n"
                    f"    if-eqz v0, :cond_ur_glass_bnv_draw\n\n"
                    f"    return-void\n\n"
                    f"    :cond_ur_glass_bnv_draw\n"
                )
                bnv_txt, n3 = pat_draw.subn(r"\g<1>\n" + draw_guard, bnv_txt, count=1)
                changed = changed or bool(n3)

                if changed:
                    with open(bnv_p, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(bnv_txt)
                    print(
                        f"\n[OK] Đã hook BottomNavigationView ({app_label}: blur={n1}, bg={n2}, onDraw={n3})"
                    )

    print(
        f"\n[OK] {app_label} frosted glass hoàn tất "
        f"(Paint.setColor={total_paint_hooks}, saveLayerAlpha={total_layer_hooks})."
    )


def _handle_contacts_glass(work_dir: str, settings=None) -> None:
    """Install Contacts (MIUIContactsT.apk) Frosted Glass & Transparency mod (A15/A16/A17)."""
    _patch_app_frosted_glass(
        work_dir,
        app_label="MIUIContactsT",
        apk_src_dir_name="MIUIContactsT_apk_src",
        bundle_name="contacts_glass",
        pkg_rel="com/android/contacts",
        helper_name="ContactsGlassHelper",
        default_app_desc="Lcom/android/contacts/ContactsApplication;",
        pref_anchor_descs=(
            "Lcom/android/contacts/preference/DisplayOptionsPreferenceFragment;",
            "Lcom/android/contacts/preference/DialpadTouchTonePreferenceFragment;",
        ),
        pref_activity_desc=None,
        hook_bottom_nav=True,
    )


def _handle_mms_glass(work_dir: str, settings=None) -> None:
    """Install Messaging (MiuiMms.apk) Frosted Glass & Transparency mod (A15/A16/A17)."""
    _patch_app_frosted_glass(
        work_dir,
        app_label="MiuiMms",
        apk_src_dir_name="MiuiMms_apk_src",
        bundle_name="mms_glass",
        pkg_rel="com/android/mms",
        helper_name="MmsGlassHelper",
        default_app_desc="Lcom/android/mms/MmsApp;",
        pref_anchor_descs=(),
        pref_activity_desc="Lcom/android/mms/ui/MessagingPreferenceActivity;",
        hook_bottom_nav=False,
    )


def _run_systemui_plugin_patch(work_dir: str, func_name: str, label: str) -> dict:
    """Invoke a patch function from ``bin/systemui_plugin/patch.py`` on ``MIUISystemUIPlugin_apk_src``."""
    import importlib.util

    apk_src = Path(work_dir) / "MIUISystemUIPlugin_apk_src"
    if not apk_src.is_dir():
        print(f"\n[WARN] Không tìm thấy {apk_src} - bỏ qua {label}")
        return {"applied": 0, "already": 0, "skipped": 1, "details": []}

    bundle_dir = _resolve_glass_bundle("systemui_plugin")
    if not bundle_dir:
        raise FileNotFoundError("Missing bin/systemui_plugin bundle directory")

    patch_py = Path(bundle_dir) / "patch.py"
    if not patch_py.is_file():
        raise FileNotFoundError(f"Missing MIUISystemUIPlugin patcher: {patch_py}")

    spec = importlib.util.spec_from_file_location("_hyperur_systemui_plugin_patch", str(patch_py))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load patch module: {patch_py}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    fn = getattr(mod, func_name)
    print(f"\n[INFO] Đang áp dụng MIUISystemUIPlugin mod: {label}...")
    summary = fn(apk_src, Path(bundle_dir))
    for line in summary.get("details", []):
        print(f"  {line}")
    print(
        f"[OK] {label}: applied={summary.get('applied', 0)}, "
        f"already={summary.get('already', 0)}, skipped={summary.get('skipped', 0)}"
    )
    return summary


def _handle_plugin_slider_percent(work_dir: str, settings=None) -> dict:
    """Add brightness/volume slider % in Control Center & Volume Panel (MIUISystemUIPlugin)."""
    return _run_systemui_plugin_patch(work_dir, "patch_slider_percent", "plugin_slider_percent")


def _handle_plugin_liquid_glass(work_dir: str, settings=None) -> dict:
    """Add Control Center Liquid Glass rim/blend + rounded sliders (MIUISystemUIPlugin)."""
    return _run_systemui_plugin_patch(work_dir, "patch_liquid_glass", "plugin_liquid_glass")


def _handle_plugin_media_blur(work_dir: str, settings=None) -> dict:
    """Add GPU blurred album art & expanded Media Player UI upgrades (MIUISystemUIPlugin)."""
    return _run_systemui_plugin_patch(work_dir, "patch_media_blur", "plugin_media_blur")


class _ApkSettingsStub:
    def __init__(self, enabled_keys: set[str]) -> None:
        for key in ALL_APK_MOD_KEYS:
            setattr(self, key, "1" if key in enabled_keys else "0")


def cleanup_apk_staging(source_dir: str | Path) -> None:
    """Remove temporary APKEditor/redivision jars, staging APKs, and *_apk_src dirs."""
    src = Path(source_dir)
    for fname in (
        "APKEditor.jar",
        "redivision.jar",
        "MiuiSystemUI_redivision.apk",
        "MiuiSystemUI.apk",
        "Settings.apk",
        "PowerKeeper.apk",
        "Joyose.apk",
        "Provision.apk",
        "MIUIContactsT.apk",
        "MiuiMms.apk",
        "MIUISystemUIPlugin.apk",
        "MIUISystemUIPlugin_redivision.apk",
    ):
        p = src / fname
        if p.is_file():
            try:
                p.unlink()
            except OSError:
                pass
    for dname in (
        "MiuiSystemUI_apk_src",
        "Settings_apk_src",
        "PowerKeeper_apk_src",
        "Joyose_apk_src",
        "Provision_apk_src",
        "MIUIContactsT_apk_src",
        "MiuiMms_apk_src",
        "MIUISystemUIPlugin_apk_src",
    ):
        d = src / dname
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)


def _ensure_ur_device_prop(source_dir: str | Path) -> None:
    """Ensure ``ro.product.ur_device=ur_global`` exists in system build.prop."""
    src = Path(source_dir)
    for cand in (src / "system" / "system" / "build.prop", src / "system" / "build.prop"):
        if cand.is_file():
            text = cand.read_text(encoding="utf-8", errors="ignore")
            if "ro.product.ur_device=" not in text:
                if text and not text.endswith("\n"):
                    text += "\n"
                text += "ro.product.ur_device=ur_global\n"
                cand.write_text(text, encoding="utf-8", newline="\n")
                print(f"[apk_mods] Added ro.product.ur_device=ur_global to {cand}", flush=True)
            return


def run_apk_mods(source_dir: str | Path, group_config: dict[str, list[str]]) -> dict[str, list[str]]:
    """Run UR-SOURCE APK mod chains (SystemUI, Settings, PowerKeeper, Provision).

    ``source_dir`` must be ``<project_dir>/Source`` containing unpacked partition
    trees (``system/``, ``system_ext/``, ...). Raises ``RuntimeError`` on any
    decompile, recompile, or restore failure so broken APKs are never shipped.
    """
    src_str = str(Path(source_dir).resolve())
    if not os.path.isdir(src_str):
        raise FileNotFoundError(f"Source directory not found: {src_str}")

    all_enabled: set[str] = set()
    for keys in group_config.values():
        all_enabled.update(keys)

    if not all_enabled:
        print("[SKIP] No APK mods enabled.", flush=True)
        return {}

    print("\n[STAGE 4.6] Applying UR-SOURCE APK mods (SystemUI, Settings, PowerKeeper, Provision)...", flush=True)
    settings_stub = _ApkSettingsStub(all_enabled)
    applied: dict[str, list[str]] = {}

    try:
        # 1. MiuiSystemUI
        sysui_keys = [k for k in SYSTEMUI_MOD_KEYS if k in set(group_config.get("systemui", []))]
        if sysui_keys:
            print(f"\n=== APK Mod: MiuiSystemUI ({', '.join(sysui_keys)}) ===", flush=True)
            export_and_decompile_miui_systemui(src_str)
            if not os.path.isdir(os.path.join(src_str, "MiuiSystemUI_apk_src")):
                raise RuntimeError("Failed to export/decompile MiuiSystemUI.apk")
            fix_recompile(src_str)
            ran: list[str] = []
            for key in sysui_keys:
                fn = globals().get(_SYSTEMUI_HANDLERS[key])
                if fn is not None:
                    print(f"--- MiuiSystemUI handler: {key} ---", flush=True)
                    fn(src_str, settings_stub)
                    ran.append(key)
            if not recompile_miui_systemui(src_str):
                raise RuntimeError("Failed to recompile MiuiSystemUI.apk")
            if not restore_recompiled_miui_systemui_to_project(src_str, src_str):
                raise RuntimeError("Failed to restore recompiled MiuiSystemUI.apk")
            applied["systemui"] = ran
            cleanup_apk_staging(src_str)

        # 2. Settings
        settings_keys = [k for k in SETTINGS_MOD_KEYS if k in set(group_config.get("settings", []))]
        if settings_keys:
            print(f"\n=== APK Mod: Settings ({', '.join(settings_keys)}) ===", flush=True)
            export_and_decompile_setting(src_str)
            if not os.path.isdir(os.path.join(src_str, "Settings_apk_src")):
                raise RuntimeError("Failed to export/decompile Settings.apk")
            ran = []
            for key in settings_keys:
                fn = globals().get(_SETTINGS_HANDLERS[key])
                if fn is not None:
                    print(f"--- Settings handler: {key} ---", flush=True)
                    fn(src_str, settings_stub)
                    ran.append(key)
            if not recompile_setting_apk(src_str):
                raise RuntimeError("Failed to recompile Settings.apk")
            if not restore_recompiled_settings_to_project(src_str, src_str):
                raise RuntimeError("Failed to restore recompiled Settings.apk")
            applied["settings"] = ran
            cleanup_apk_staging(src_str)

        # 3. PowerKeeper
        pk_keys = [k for k in POWERKEEPER_MOD_KEYS if k in set(group_config.get("powerkeeper", []))]
        if pk_keys:
            print(f"\n=== APK Mod: PowerKeeper ({', '.join(pk_keys)}) ===", flush=True)
            if not export_and_decompile_powerkeeper(src_str):
                raise RuntimeError("Failed to export/decompile PowerKeeper.apk")
            ran = []
            for key in pk_keys:
                fn = globals().get(_POWERKEEPER_HANDLERS[key])
                if fn is not None:
                    print(f"--- PowerKeeper handler: {key} ---", flush=True)
                    fn(src_str, settings_stub)
                    ran.append(key)
            if "fix_notification_powerkeeper" in ran:
                _ensure_ur_device_prop(src_str)
            if not recompile_powerkeeper_apk(src_str):
                raise RuntimeError("Failed to recompile PowerKeeper.apk")
            if not restore_recompiled_powerkeeper_to_project(src_str, src_str):
                raise RuntimeError("Failed to restore recompiled PowerKeeper.apk")
            applied["powerkeeper"] = ran
            cleanup_apk_staging(src_str)

        # 4. Provision
        prov_keys = [k for k in PROVISION_MOD_KEYS if k in set(group_config.get("provision", []))]
        if prov_keys:
            print(f"\n=== APK Mod: Provision ({', '.join(prov_keys)}) ===", flush=True)
            if not export_and_decompile_provision(src_str):
                raise RuntimeError("Failed to export/decompile Provision.apk")
            ran = []
            for key in prov_keys:
                fn = globals().get(_PROVISION_HANDLERS[key])
                if fn is not None:
                    print(f"--- Provision handler: {key} ---", flush=True)
                    fn(src_str, settings_stub)
                    ran.append(key)
            if not recompile_provision_apk(src_str):
                raise RuntimeError("Failed to recompile Provision.apk")
            if not restore_recompiled_provision_to_project(src_str, src_str):
                raise RuntimeError("Failed to restore recompiled Provision.apk")
            applied["provision"] = ran
            cleanup_apk_staging(src_str)

        # 5. Joyose
        joyose_keys = [k for k in JOYOSE_MOD_KEYS if k in set(group_config.get("joyose", []))]
        if joyose_keys:
            if _find_joyose_apk(src_str) is None:
                print("\n[WARN] Không tìm thấy Joyose.apk trong ROM - bỏ qua patch Joyose", flush=True)
            else:
                print(f"\n=== APK Mod: Joyose ({', '.join(joyose_keys)}) ===", flush=True)
                if not export_and_decompile_joyose(src_str):
                    raise RuntimeError("Failed to export/decompile Joyose.apk")
                ran = []
                for key in joyose_keys:
                    fn = globals().get(_JOYOSE_HANDLERS[key])
                    if fn is not None:
                        print(f"--- Joyose handler: {key} ---", flush=True)
                        fn(src_str, settings_stub)
                        ran.append(key)
                if not recompile_joyose_apk(src_str):
                    raise RuntimeError("Failed to recompile Joyose.apk")
                if not restore_recompiled_joyose_to_project(src_str, src_str):
                    raise RuntimeError("Failed to restore recompiled Joyose.apk")
                applied["joyose"] = ran
                cleanup_apk_staging(src_str)

        # 6. MIUIContactsT (product/priv-app/MIUIContactsT/MIUIContactsT.apk)
        contacts_keys = [k for k in CONTACTS_MOD_KEYS if k in set(group_config.get("contacts", []))]
        if contacts_keys:
            if _find_contacts_apk(src_str) is None:
                print("\n[WARN] Không tìm thấy MIUIContactsT.apk trong ROM - bỏ qua patch Contacts", flush=True)
            else:
                print(f"\n=== APK Mod: MIUIContactsT ({', '.join(contacts_keys)}) ===", flush=True)
                if not export_and_decompile_contacts(src_str):
                    raise RuntimeError("Failed to export/decompile MIUIContactsT.apk")
                ran = []
                for key in contacts_keys:
                    fn = globals().get(_CONTACTS_HANDLERS[key])
                    if fn is not None:
                        print(f"--- MIUIContactsT handler: {key} ---", flush=True)
                        fn(src_str, settings_stub)
                        ran.append(key)
                if not recompile_contacts_apk(src_str):
                    raise RuntimeError("Failed to recompile MIUIContactsT.apk")
                if not restore_recompiled_contacts_to_project(src_str, src_str):
                    raise RuntimeError("Failed to restore recompiled MIUIContactsT.apk")
                applied["contacts"] = ran
                cleanup_apk_staging(src_str)

        # 7. MiuiMms (product/priv-app/MiuiMms/MiuiMms.apk)
        mms_keys = [k for k in MMS_MOD_KEYS if k in set(group_config.get("mms", []))]
        if mms_keys:
            if _find_mms_apk(src_str) is None:
                print("\n[WARN] Không tìm thấy MiuiMms.apk trong ROM - bỏ qua patch MiuiMms", flush=True)
            else:
                print(f"\n=== APK Mod: MiuiMms ({', '.join(mms_keys)}) ===", flush=True)
                if not export_and_decompile_mms(src_str):
                    raise RuntimeError("Failed to export/decompile MiuiMms.apk")
                ran = []
                for key in mms_keys:
                    fn = globals().get(_MMS_HANDLERS[key])
                    if fn is not None:
                        print(f"--- MiuiMms handler: {key} ---", flush=True)
                        fn(src_str, settings_stub)
                        ran.append(key)
                if not recompile_mms_apk(src_str):
                    raise RuntimeError("Failed to recompile MiuiMms.apk")
                if not restore_recompiled_mms_to_project(src_str, src_str):
                    raise RuntimeError("Failed to restore recompiled MiuiMms.apk")
                applied["mms"] = ran
                cleanup_apk_staging(src_str)

        # 8. MIUISystemUIPlugin (product/app/MIUISystemUIPlugin/MIUISystemUIPlugin.apk)
        plugin_keys = [k for k in PLUGIN_MOD_KEYS if k in set(group_config.get("plugin", []))]
        if plugin_keys:
            if _find_systemui_plugin_apk(src_str) is None:
                print(
                    "\n[WARN] Không tìm thấy MIUISystemUIPlugin.apk trong ROM - bỏ qua patch MIUISystemUIPlugin",
                    flush=True,
                )
            else:
                print(f"\n=== APK Mod: MIUISystemUIPlugin ({', '.join(plugin_keys)}) ===", flush=True)
                if not export_and_decompile_systemui_plugin(src_str):
                    raise RuntimeError("Failed to export/decompile MIUISystemUIPlugin.apk")
                ran = []
                for key in plugin_keys:
                    fn = globals().get(_PLUGIN_HANDLERS[key])
                    if fn is not None:
                        print(f"--- MIUISystemUIPlugin handler: {key} ---", flush=True)
                        fn(src_str, settings_stub)
                        ran.append(key)
                if not recompile_systemui_plugin_apk(src_str):
                    raise RuntimeError("Failed to recompile MIUISystemUIPlugin.apk")
                if not restore_recompiled_systemui_plugin_to_project(src_str, src_str):
                    raise RuntimeError("Failed to restore recompiled MIUISystemUIPlugin.apk")
                applied["plugin"] = ran
                cleanup_apk_staging(src_str)
    finally:
        cleanup_apk_staging(src_str)

    print("\n=== APK Mod Summary ===", flush=True)
    for app, keys in applied.items():
        print(f"  {app} ({len(keys)}): {', '.join(keys)}", flush=True)
    print("=======================\n", flush=True)
    return applied



