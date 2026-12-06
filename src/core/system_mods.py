#!/usr/bin/env python3
"""Headless UR-SOURCE system/partition mods (Stage 4.7).

Ported directly from UR-SOURCE/src/tkui/tool.py with zero tkinter / GUI /
project_manger dependencies. All functions operate on ``source_dir``
(``<project_dir>/Source`` containing unpacked partition folders).
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import stat
from pathlib import Path

# <repo_root> = three levels above src/core/system_mods.py
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
cwd_path = str(REPO_ROOT)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _remove_path_force(p: str) -> bool:
    if not p or not os.path.lexists(p):
        return True

    def _on_err(_func, target, _exc_info):
        try:
            os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        except OSError:
            pass
        try:
            if os.path.isdir(target) and not os.path.islink(target):
                os.rmdir(target)
            else:
                os.remove(target)
        except OSError:
            pass

    try:
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p, onerror=_on_err)
        else:
            os.remove(p)
    except (OSError, FileNotFoundError):
        pass
    return not os.path.lexists(p)


def _read_text(path: str, fallback: str = "") -> str:
    if not path or not os.path.isfile(path):
        return fallback
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return fh.read()
    except OSError:
        return fallback


def _write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", errors="ignore", newline="\n") as fh:
        fh.write(content)


def _get_build_prop_value(work: str, key: str) -> str | None:
    if not work or not key:
        return None
    key_eq = f"{key}="
    key_eq_lc = f"{key.lower()}="
    candidates = []
    try:
        for dirpath, _dirnames, filenames in os.walk(work):
            for fn in filenames:
                if fn == "build.prop":
                    candidates.append(os.path.join(dirpath, fn))
    except OSError:
        return None
    candidates.sort(key=lambda p: (p.count(os.sep), p))
    for path in candidates:
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#"):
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
            continue
    return None


def _find_first_by_name(root: str, name: str) -> str | None:
    if not root or not os.path.isdir(root):
        return None
    for dirpath, dirnames, filenames in os.walk(root):
        if name in filenames:
            return os.path.join(dirpath, name)
        if name in dirnames:
            return os.path.join(dirpath, name)
    return None


def _insert_lines_after(file_path: str, target_line: str, insert_lines: list[str], guard_text: str = "") -> bool:
    if not os.path.isfile(file_path):
        print(f"    [WARN] File not found: {file_path}")
        return False
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            lines = fh.readlines()
        content_str = "".join(lines)
        if guard_text and guard_text in content_str:
            print(f"    [SKIP] {os.path.basename(file_path)}: guard already present")
            return True
        target_idx = -1
        for idx, line in enumerate(lines):
            if target_line in line:
                target_idx = idx
                break
        if target_idx == -1:
            print(f"    [WARN] Target line not found in {os.path.basename(file_path)}: {target_line[:80]}")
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
                ins += "\n"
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
        with open(file_path, "w", encoding="utf-8", errors="ignore", newline="\n") as fh:
            fh.writelines(lines)
        return True
    except Exception as exc:
        print(f"    [ERROR] Insert failed on {os.path.basename(file_path)}: {exc}")
        return False


def _normalize_unix_newlines(file_path: str) -> None:
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
        content = content.replace("\r\n", "\n").replace("\r", "\n")
        with open(file_path, "w", encoding="utf-8", errors="ignore", newline="\n") as fh:
            fh.write(content)
    except Exception as exc:
        print(f"    [WARN] Normalize newlines failed for {os.path.basename(file_path)}: {exc}")


def _relax_privapp_permissions(work_dir: str) -> None:
    """Relax ``ro.control_privapp_permissions=enforce`` -> ``log`` across build.prop files."""
    rewritten = 0
    for root, _dirs, files in os.walk(work_dir):
        if "build.prop" not in files:
            continue
        bp = os.path.join(root, "build.prop")
        text = _read_text(bp, "")
        new_text = re.sub(
            r"(?m)^ro\.control_privapp_permissions=enforce\s*$",
            "ro.control_privapp_permissions=log",
            text,
        )
        if new_text != text:
            _write_text(bp, new_text)
            rewritten += 1
    if rewritten:
        print(f"[system_mods] Relaxed ro.control_privapp_permissions=enforce -> log in {rewritten} build.prop file(s)", flush=True)


# ---------------------------------------------------------------------------
# 1. Auto Debloat
# ---------------------------------------------------------------------------

DEFAULT_DEBLOAT_FILE = os.path.join(cwd_path, "bin", "debloat", "debloat.txt")

DEBLOAT_PARTITIONS = [
    "product/app",
    "product/data-app",
    "product/priv-app",
    "product/overlay",
    "system/system/app",
    "system/system/priv-app",
    "system/system/data-app",
    "system_ext/app",
    "system_ext/priv-app",
    "system_ext/data-app",
    "mi_ext/product/app",
    "mi_ext/product/data-app",
    "mi_ext/product/priv-app",
    "mi_ext/system/app",
    "mi_ext/system/priv-app",
    "mi_ext/system_ext/app",
    "vendor/app",
    "vendor/priv-app",
    "odm/app",
    "odm/priv-app",
]

DEBLOAT_EXTRA_FILES = [
    "product/etc/permissions/cn.google.services.xml",
    "product/etc/permissions/com.google.android.gms.xml",
    "product/etc/permissions/privapp-permissions-google.xml",
    "product/etc/permissions/privapp-permissions-microsoft.xml",
    "product/etc/permissions/privapp-permissions-facebook.xml",
    "product/etc/sysconfig/Google-Config-v2.xml",
    "product/etc/sysconfig/pixel.xml",
    "system_ext/etc/permissions/privapp-permissions-google.xml",
    "mi_ext/etc/permissions/cn.google.services.xml",
]


def _parse_wildcard_entries(raw_lines: list[str], tag: str) -> list[tuple[str, re.Pattern]]:
    entries = []
    seen = set()
    for raw in raw_lines:
        if not raw:
            continue
        name = raw.split("#", 1)[0].strip().rstrip(",").strip()
        if not name or name in seen:
            continue
        seen.add(name)
        pattern = re.escape(name).replace(r"\*", ".*").replace(r"\?", ".")
        try:
            entries.append((name, re.compile(f"^{pattern}$")))
        except re.error as exc:
            print(f"[{tag}] Skipping invalid pattern '{name}': {exc}")
    return entries


def debloat_apps(work_dir: str, debloat_file: str | None = None) -> int:
    debloat_file = debloat_file or DEFAULT_DEBLOAT_FILE
    if not os.path.isfile(debloat_file):
        print(f"[debloat] List not found: {debloat_file}")
        return 0
    with open(debloat_file, "r", encoding="utf-8", errors="ignore") as fh:
        entries = _parse_wildcard_entries(fh.readlines(), "debloat")
    if not entries:
        print(f"[debloat] Empty list: {debloat_file}")
        return 0

    print(f"[debloat] Starting using list: {os.path.basename(debloat_file)}", flush=True)
    total = 0
    for partition in DEBLOAT_PARTITIONS:
        part_dir = os.path.join(work_dir, partition)
        if not os.path.isdir(part_dir):
            continue
        for child in sorted(os.listdir(part_dir)):
            target = os.path.join(part_dir, child)
            if not (os.path.isdir(target) or os.path.isfile(target)):
                continue
            for raw_name, regex in entries:
                if regex.match(child):
                    if _remove_path_force(target):
                        total += 1
                        print(f"[debloat] Removed {os.path.relpath(target, work_dir)} ({raw_name})")
                    break

    for rel in DEBLOAT_EXTRA_FILES:
        target = os.path.join(work_dir, rel)
        if os.path.isfile(target) and _remove_path_force(target):
            total += 1
            print(f"[debloat] Removed file: {rel}")

    print(f"[debloat] Done! Removed {total} item(s).", flush=True)
    return total


# ---------------------------------------------------------------------------
# 2. Move data-app to priv-app
# ---------------------------------------------------------------------------

DEFAULT_MOVE_DATA_APP_LIST = os.path.join(cwd_path, "bin", "Move data-app to priv-app", "List.txt")
MOVE_DATA_APP_SOURCES = ("product/app", "product/data-app")
MOVE_DATA_APP_DEST = "product/priv-app"


def move_data_app_to_priv_app(work_dir: str, list_file: str | None = None) -> int:
    list_file = list_file or DEFAULT_MOVE_DATA_APP_LIST
    if not os.path.isfile(list_file):
        print(f"[move_priv] List not found: {list_file}")
        return 0
    with open(list_file, "r", encoding="utf-8", errors="ignore") as fh:
        entries = _parse_wildcard_entries(fh.readlines(), "move_priv")
    if not entries:
        print(f"[move_priv] Empty list: {list_file}")
        return 0

    dest_abs = os.path.join(work_dir, MOVE_DATA_APP_DEST)
    os.makedirs(dest_abs, exist_ok=True)
    moved_names: list[str] = []

    for src_rel in MOVE_DATA_APP_SOURCES:
        src_dir = os.path.join(work_dir, src_rel)
        if not os.path.isdir(src_dir):
            continue
        for child in sorted(os.listdir(src_dir)):
            src_path = os.path.join(src_dir, child)
            if not os.path.isdir(src_path):
                continue
            if not any(regex.match(child) for _, regex in entries):
                continue
            dst_path = os.path.join(dest_abs, child)
            if os.path.exists(dst_path):
                _remove_path_force(dst_path)
            shutil.move(src_path, dst_path)
            moved_names.append(child)

    print(f"[move_priv] Done. Moved {len(moved_names)} [{', '.join(moved_names)}]", flush=True)
    return len(moved_names)


# ---------------------------------------------------------------------------
# 3. Copy GMS
# ---------------------------------------------------------------------------

DEFAULT_GMS_SOURCE = os.path.join(cwd_path, "bin", "gms")

GMS_COPY_MAP = (
    ("system_ext/etc/permissions", "system_ext/etc/permissions"),
    ("product/etc/permissions", "product/etc/permissions"),
    ("product/etc/sysconfig", "product/etc/sysconfig"),
    ("product/etc/precust_theme", "product/etc/precust_theme"),
    ("product/app", "product/app"),
    ("product/priv-app", "product/priv-app"),
    ("product/overlay", "product/overlay"),
    ("system_ext/app", "system_ext/app"),
    ("system_ext/priv-app", "system_ext/priv-app"),
    ("system_ext/overlay", "system_ext/overlay"),
)


def copy_gms_to_product(work_dir: str, source_root: str | None = None) -> int:
    source_root = source_root or DEFAULT_GMS_SOURCE
    if not os.path.isdir(source_root):
        print(f"[copy_gms] GMS source folder not found: {source_root} (skipped)")
        return 0

    total_copied = 0
    for src_rel, dst_rel in GMS_COPY_MAP:
        src_abs = os.path.join(source_root, src_rel)
        if not os.path.isdir(src_abs):
            continue
        has_files = any(files for _, _, files in os.walk(src_abs))
        if not has_files:
            continue
        dst_abs = os.path.join(work_dir, dst_rel)
        os.makedirs(dst_abs, exist_ok=True)
        shutil.copytree(src_abs, dst_abs, dirs_exist_ok=True)
        count = sum(len(files) for _, _, files in os.walk(src_abs))
        total_copied += count
        print(f"[copy_gms] {src_rel} -> {dst_rel}: copied {count} file(s)", flush=True)

    print(f"[copy_gms] Done. Total copied: {total_copied}", flush=True)
    return total_copied


# ---------------------------------------------------------------------------
# 4. Copy Multi-Language Overlays
# ---------------------------------------------------------------------------

DEFAULT_LANG_OVERLAY_SOURCE = os.path.join(cwd_path, "bin", "overlay_language")
DEFAULT_LANG_OVERLAY_DEST = "product/overlay"


def copy_lang_to_overlay(work_dir: str, source: str | None = None) -> int:
    source = source or DEFAULT_LANG_OVERLAY_SOURCE
    if not os.path.isdir(source):
        print(f"[copy_lang] Source folder not found: {source} (skipped)")
        return 0
    dest_abs = os.path.join(work_dir, DEFAULT_LANG_OVERLAY_DEST)
    os.makedirs(dest_abs, exist_ok=True)
    copied = 0
    for name in sorted(os.listdir(source)):
        src = os.path.join(source, name)
        if not os.path.isfile(src):
            continue
        shutil.copyfile(src, os.path.join(dest_abs, name))
        copied += 1
    print(f"[copy_lang] Done. Copied {copied} overlay file(s) -> {DEFAULT_LANG_OVERLAY_DEST}", flush=True)
    return copied


# ---------------------------------------------------------------------------
# 5. Auto Q-Fix
# ---------------------------------------------------------------------------

DEFAULT_QFIX_SOURCE = os.path.join(cwd_path, "bin", "q_fix")

Q_FIX_BUILD_PROP_CANDIDATES = (
    "mi_ext/etc/build.prop",
    "build.prop",
    "system/build.prop",
    "system/system/build.prop",
    "vendor/build.prop",
    "product/build.prop",
    "odm/build.prop",
    "odm/etc/build.prop",
    "config/build.prop",
)

Q_FIX_CODENAME_KEYS = (
    "ro.product.mod_device",
    "ro.product.odm.device",
    "ro.product.device",
    "ro.product.system.device",
    "ro.product.vendor.device",
    "ro.product.board",
    "ro.product.name",
)


def _read_codename_for_qfix(work_dir: str) -> str | None:
    for rel in Q_FIX_BUILD_PROP_CANDIDATES:
        path = os.path.join(work_dir, rel)
        if not os.path.isfile(path):
            continue
        file_props: dict[str, str] = {}
        for line in _read_text(path, "").splitlines():
            line = line.strip()
            if not line or "=" not in line or line.startswith("#"):
                continue
            k, v = line.split("=", 1)
            file_props[k.strip()] = v.strip()
        for key in Q_FIX_CODENAME_KEYS:
            val = file_props.get(key, "")
            if val:
                print(f"[q_fix] Detected codename from {rel}: {key}={val}")
                return val
    return None


def add_q_fix(work_dir: str, source: str | None = None) -> bool:
    src_root = source or DEFAULT_QFIX_SOURCE
    src_bin = os.path.join(src_root, "q_fix")
    if not os.path.isfile(src_bin):
        print(f"[q_fix] Source binary not found: {src_bin} (skipped)")
        return False

    codename = _read_codename_for_qfix(work_dir)
    if not codename:
        print("[q_fix] ABORT: could not determine device codename from build.prop; skipping q_fix.")
        return False

    # 1. Copy q_fix binary
    dst_bin = os.path.join(work_dir, "system", "system", "bin", "q_fix")
    os.makedirs(os.path.dirname(dst_bin), exist_ok=True)
    shutil.copyfile(src_bin, dst_bin)
    try:
        os.chmod(dst_bin, 0o755)
    except OSError:
        pass
    print("[q_fix] Copied binary -> system/system/bin/q_fix")

    # 2. Patch config/system_file_contexts
    ctx_src = os.path.join(src_root, "system_file_contexts.txt")
    ctx_dst = os.path.join(work_dir, "config", "system_file_contexts")
    ctx_content = _read_text(ctx_src, "").rstrip() + "\n"
    ctx_existing = _read_text(ctx_dst, "")
    if "/system/system/bin/q_fix u:object_r:q_fix_exec:s0" not in ctx_existing:
        _write_text(ctx_dst, (ctx_existing.rstrip() + "\n" + ctx_content).lstrip("\n"))
        print("[q_fix] Patched config/system_file_contexts")

    # 3. Patch init.rc
    init_src = os.path.join(src_root, "init.rc")
    init_dst = os.path.join(work_dir, "system", "system", "etc", "init", "hw", "init.rc")
    init_tpl = _read_text(init_src, "")
    if init_tpl:
        block = init_tpl.replace("{ro.product.odm.device}", codename)
        existing = _read_text(init_dst, "")
        if "q_fix -n ro.bootloader" not in existing:
            _write_text(init_dst, (existing.rstrip() + "\n" + block).lstrip("\n"))
            print("[q_fix] Patched system/system/etc/init/hw/init.rc")

    # 4. Patch plat_sepolicy.cil
    se_src = os.path.join(src_root, "plat_sepolicy.cil.txt")
    se_dst = os.path.join(work_dir, "system", "system", "etc", "selinux", "plat_sepolicy.cil")
    se_block = _read_text(se_src, "").strip()
    if se_block:
        existing = _read_text(se_dst, "")
        if "(type q_fix_exec)" not in existing:
            _write_text(se_dst, (existing.rstrip() + "\n\n" + se_block + "\n").lstrip("\n"))
            print("[q_fix] Patched system/system/etc/selinux/plat_sepolicy.cil")

    # 5. Patch plat_file_contexts (sorted insertion)
    pfc_src = os.path.join(src_root, "plat_file_contexts.txt")
    pfc_dst = os.path.join(work_dir, "system", "system", "etc", "selinux", "plat_file_contexts")
    pfc_line = _read_text(pfc_src, "").rstrip()
    if pfc_line:
        existing_lines = _read_text(pfc_dst, "").splitlines()
        if not any("q_fix" in ln for ln in existing_lines):
            new_lines = sorted(list(existing_lines) + [pfc_line])
            _write_text(pfc_dst, "\n".join(new_lines) + "\n")
            print("[q_fix] Patched system/system/etc/selinux/plat_file_contexts")

    print(f"[q_fix] Done (codename={codename})", flush=True)
    return True


# ---------------------------------------------------------------------------
# 6. Auto Add APK (bin/App/<OS>_<Ax>)
# ---------------------------------------------------------------------------

DEFAULT_APP_MOD_BASE = os.path.join(cwd_path, "bin", "App")
DEFAULT_APP_MOD_THERMAL_FILE = os.path.join(DEFAULT_APP_MOD_BASE, "thermallevel_to_fps.xml")
APP_MOD_THERMAL_DEST = "vendor/etc/display/thermallevel_to_fps.xml"
APP_MOD_PARTITION_ROOTS = ("product", "system_ext", "system")


def _resolve_partition_root(work: str, name: str) -> str | None:
    for root_name in APP_MOD_PARTITION_ROOTS:
        cand = os.path.join(work, root_name)
        if os.path.isdir(cand):
            return cand
    cand = os.path.join(work, name)
    return cand if os.path.isdir(cand) else None


def _merge_item(src: str, dst: str) -> bool:
    if not os.path.lexists(src):
        return False
    if not _remove_path_force(dst):
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.isdir(src) and not os.path.islink(src):
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)
    return True


def _merge_folder(src: str, dst: str) -> int:
    if not src or not os.path.isdir(src):
        return 0
    os.makedirs(dst, exist_ok=True)
    count = 0
    for name in os.listdir(src):
        if _merge_item(os.path.join(src, name), os.path.join(dst, name)):
            count += 1
    return count


def _replace_apk_in_project(work: str, src_apk: str) -> int:
    apk_name = os.path.basename(src_apk)
    replaced = 0
    for dirpath, _dirs, files in os.walk(work):
        if apk_name in files:
            if _merge_item(src_apk, os.path.join(dirpath, apk_name)):
                replaced += 1
    return replaced


def apply_app_mod(work_dir: str, miui_ver_raw: str | None, android_ver: str | int | None, app_base: str | None = None) -> int:
    app_base = app_base or DEFAULT_APP_MOD_BASE
    if not os.path.isdir(app_base):
        print(f"[AppMod] Source folder not found: {app_base} (skipped)")
        return 0

    os_key = ""
    if miui_ver_raw:
        u = str(miui_ver_raw).upper()
        if u.startswith("OS") and len(u) > 2 and u[2].isdigit():
            os_key = "OS" + u[2]
        elif u.startswith("OS.") and len(u) > 3 and u[3].isdigit():
            os_key = "OS" + u[3]

    android_clean = ""
    if android_ver is not None:
        s = str(android_ver).strip()
        if s[:1] in ("A", "a"):
            s = s[1:]
        digits = "".join(ch for ch in s if ch.isdigit())
        android_clean = digits[:2] if len(digits) >= 2 else digits

    candidates = []
    if os_key and android_clean:
        candidates.append(os.path.join(app_base, f"{os_key}_{android_clean}"))
        candidates.append(os.path.join(app_base, f"{os_key}_A{android_clean}"))
    if os_key:
        candidates.append(os.path.join(app_base, os_key))
        for entry in sorted(os.listdir(app_base)):
            full = os.path.join(app_base, entry)
            if os.path.isdir(full) and (entry.startswith(f"{os_key}_") or entry == os_key):
                candidates.append(full)

    os_version_dir = next((c for c in candidates if os.path.isdir(c)), "")
    total = 0
    priv_root = _resolve_partition_root(work_dir, "product")

    if os_version_dir:
        print(f"[AppMod] Matched bundle: {os.path.basename(os_version_dir)}", flush=True)
        priv_src = os.path.join(os_version_dir, "priv-app")
        if priv_root and os.path.isdir(priv_src):
            total += _merge_folder(priv_src, os.path.join(priv_root, "priv-app"))

        perm_src = os.path.join(os_version_dir, "permissions")
        perm_dst = next(
            (os.path.join(work_dir, p, "etc", "permissions") for p in APP_MOD_PARTITION_ROOTS if os.path.isdir(os.path.join(work_dir, p, "etc", "permissions"))),
            os.path.join(priv_root, "etc", "permissions") if priv_root else None,
        )
        if perm_dst and os.path.isdir(perm_src):
            total += _merge_folder(perm_src, perm_dst)

        for p in APP_MOD_PARTITION_ROOTS:
            cn_xml = os.path.join(work_dir, p, "etc", "permissions", "cn.google.services.xml")
            if os.path.isfile(cn_xml):
                _remove_path_force(cn_xml)

        for fn in sorted(os.listdir(os_version_dir)):
            if fn.lower().endswith(".apk"):
                replaced = _replace_apk_in_project(work_dir, os.path.join(os_version_dir, fn))
                if replaced:
                    total += replaced
                    print(f"[AppMod] Replaced {replaced}x {fn}")
    else:
        print(f"[AppMod] No version folder matched (os={os_key!r}, android={android_clean!r})")

    thermal_src = os.path.join(app_base, "thermallevel_to_fps.xml")
    if os.path.isfile(thermal_src):
        thermal_dst = os.path.join(work_dir, *APP_MOD_THERMAL_DEST.split("/"))
        os.makedirs(os.path.dirname(thermal_dst), exist_ok=True)
        shutil.copy2(thermal_src, thermal_dst)
        total += 1

    print(f"[AppMod] Done! {total} item(s) copied/merged.", flush=True)
    return total


def add_apk(work_dir: str, app_base: str | None = None) -> int:
    miui_ver_raw = _get_build_prop_value(work_dir, "ro.mi.os.version.incremental") or _get_build_prop_value(work_dir, "ro.miui.ui.version.name")
    android_ver = _get_build_prop_value(work_dir, "ro.system.build.version.release") or _get_build_prop_value(work_dir, "ro.build.version.release")
    if not miui_ver_raw or not android_ver:
        print("[AppMod] Cannot determine OS / Android version from build.prop; skipping.")
        return 0
    return apply_app_mod(work_dir, miui_ver_raw, android_ver, app_base=app_base)


# ---------------------------------------------------------------------------
# 7. Copy Media
# ---------------------------------------------------------------------------

DEFAULT_MEDIA_SOURCE = os.path.join(cwd_path, "bin", "media")
MEDIA_DEST = "product/media"


def copy_media_to_project(work_dir: str, source: str | None = None) -> int:
    src = source or DEFAULT_MEDIA_SOURCE
    if not os.path.isdir(src):
        print(f"[copy_media] Source folder not found: {src} (skipped)")
        return 0
    dst = os.path.join(work_dir, MEDIA_DEST)
    os.makedirs(dst, exist_ok=True)
    copied = 0
    for dirpath, _dirs, files in os.walk(src):
        rel = os.path.relpath(dirpath, src)
        target_dir = dst if rel == "." else os.path.join(dst, rel)
        os.makedirs(target_dir, exist_ok=True)
        for name in files:
            shutil.copy2(os.path.join(dirpath, name), os.path.join(target_dir, name))
            copied += 1
    print(f"[copy_media] Done. Copied {copied} file(s) -> {MEDIA_DEST}", flush=True)
    return copied


# ---------------------------------------------------------------------------
# 8. Fonts Mod (ported from nothingsvn UpdateFile/Fonts/update.sh)
# ---------------------------------------------------------------------------

DEFAULT_FONTS_SOURCE = os.path.join(cwd_path, "bin", "fonts")
_HYPEROS_MISANS_REMOVE = ("MiSansLatinVF.ttf", "MiSansVF.ttf", "MiSansVF_Overlay.ttf")


def _is_global_rom_for_fonts(work_dir: str) -> bool:
    """Return True if ROM is Global / non-China (matching nothingsvn Fonts/update.sh)."""
    region = _get_build_prop_value(work_dir, "ro.miui.build.region")
    if region:
        return region.strip().lower() != "cn"

    mod_dev = _get_build_prop_value(work_dir, "ro.product.mod_device")
    if mod_dev and mod_dev.strip().lower().endswith("_global"):
        return True

    inc = _get_build_prop_value(work_dir, "ro.mi.os.version.incremental") or _get_build_prop_value(
        work_dir, "ro.miui.ui.version.name"
    )
    if inc:
        u = inc.strip().upper()
        if "CNXM" in u:
            return False
        if re.search(r"(?:MI|EU|IN|ID|RU|TW|TR|JP)XM", u):
            return True

    dev_type_file = REPO_ROOT / "bin" / "ddevice" / "device_type.txt"
    if dev_type_file.is_file():
        dt = _read_text(str(dev_type_file), "").strip()
        if dt and dt.lower() != "china":
            return True

    return False


def _detect_fonts_rom_profile(work_dir: str) -> tuple[str, int]:
    """Detect ``(rom_os, android_ver)`` where ``rom_os`` is ``'MIUI'`` or ``'HyperOS'``."""
    miui_ver_raw = (
        _get_build_prop_value(work_dir, "ro.mi.os.version.incremental")
        or _get_build_prop_value(work_dir, "ro.miui.ui.version.name")
        or ""
    ).strip()

    u = miui_ver_raw.upper()
    if u.startswith("OS"):
        rom_os = "HyperOS"
    elif re.match(r"^(?:V1[234]|MIUI)", u):
        rom_os = "MIUI"
    else:
        rom_os_txt = REPO_ROOT / "bin" / "ddevice" / "rom_os.txt"
        rom_os_val = _read_text(str(rom_os_txt), "").strip().upper() if rom_os_txt.is_file() else ""
        rom_os = "MIUI" if rom_os_val == "MIUI" else "HyperOS"

    android_ver: int | None = None
    rel_raw = (
        _get_build_prop_value(work_dir, "ro.system.build.version.release")
        or _get_build_prop_value(work_dir, "ro.build.version.release")
        or ""
    ).strip()
    m_rel = re.match(r"(\d+)", rel_raw)
    if m_rel:
        android_ver = int(m_rel.group(1))
    else:
        sdk_raw = (
            _get_build_prop_value(work_dir, "ro.system.build.version.sdk")
            or _get_build_prop_value(work_dir, "ro.build.version.sdk")
            or ""
        ).strip()
        if sdk_raw.isdigit():
            sdk = int(sdk_raw)
            android_ver = {33: 13, 34: 14, 35: 15, 36: 16}.get(sdk, max(13, sdk - 20))

    if android_ver is None:
        android_ver = 14

    return rom_os, android_ver


def _copy_ttf_dir(src_dir: str, dst_dir: str) -> int:
    """Copy top-level ``*.ttf`` files from ``src_dir`` into ``dst_dir`` (unlinking symlinks)."""
    if not os.path.isdir(src_dir):
        return 0
    os.makedirs(dst_dir, exist_ok=True)
    copied = 0
    for fname in sorted(os.listdir(src_dir)):
        if not fname.lower().endswith(".ttf"):
            continue
        src_file = os.path.join(src_dir, fname)
        if not os.path.isfile(src_file):
            continue
        dst_file = os.path.join(dst_dir, fname)
        if os.path.islink(dst_file):
            os.unlink(dst_file)
        shutil.copy2(src_file, dst_file)
        copied += 1
    return copied


def apply_fonts_mod(work_dir: str, source: str | None = None) -> int:
    src_fonts = source or DEFAULT_FONTS_SOURCE
    if not os.path.isdir(src_fonts) or not any(files for _, _, files in os.walk(src_fonts)):
        print(f"[fonts_mod] Source folder missing or empty: {src_fonts} (skipped)")
        return 0

    if _is_global_rom_for_fonts(work_dir):
        print("[fonts_mod] Global ROM detected; skipping font replacement.", flush=True)
        return 0

    sar_sys = os.path.join(work_dir, "system", "system")
    non_sar_sys = os.path.join(work_dir, "system")
    if os.path.isdir(sar_sys):
        system_root = sar_sys
    elif os.path.isdir(non_sar_sys):
        system_root = non_sar_sys
    else:
        print(f"[fonts_mod] system/ partition not found in {work_dir}")
        return 0

    system_fonts = os.path.join(system_root, "fonts")
    system_etc = os.path.join(system_root, "etc")
    product_root = _resolve_partition_root(work_dir, "product")

    hyperos_dir = os.path.join(src_fonts, "HyperOS")
    miui_dir = os.path.join(src_fonts, "MIUI")
    copied = 0

    if os.path.isdir(hyperos_dir) or os.path.isdir(miui_dir):
        rom_os, android_ver = _detect_fonts_rom_profile(work_dir)
        if rom_os == "MIUI":
            fonts_xml_src = os.path.join(miui_dir, "fonts.xml")
            if os.path.isfile(fonts_xml_src):
                os.makedirs(system_etc, exist_ok=True)
                shutil.copy2(fonts_xml_src, os.path.join(system_etc, "fonts.xml"))
                copied += 1
            copied += _copy_ttf_dir(miui_dir, system_fonts)
            print(
                f"[fonts_mod] MIUI China ROM: copied {copied} file(s) -> "
                f"{os.path.relpath(system_fonts, work_dir)} & etc/fonts.xml",
                flush=True,
            )
            return copied

        # HyperOS (OS1/OS2/OS3/OS4+)
        for rm_name in _HYPEROS_MISANS_REMOVE:
            rm_target = os.path.join(system_fonts, rm_name)
            if os.path.lexists(rm_target):
                _remove_path_force(rm_target)

        sys_copied = _copy_ttf_dir(hyperos_dir, system_fonts)
        copied += sys_copied

        prod_copied = 0
        a14_dir = os.path.join(hyperos_dir, "A14")
        if android_ver >= 14 and product_root and os.path.isdir(a14_dir):
            product_fonts = os.path.join(product_root, "fonts")
            prod_copied = _copy_ttf_dir(a14_dir, product_fonts)
            copied += prod_copied

        print(
            f"[fonts_mod] HyperOS A{android_ver} China ROM: copied {sys_copied} -> "
            f"{os.path.relpath(system_fonts, work_dir)}"
            + (f", {prod_copied} -> {os.path.relpath(os.path.join(product_root, 'fonts'), work_dir)}" if prod_copied else ""),
            flush=True,
        )
        return copied

    # Fallback for legacy flat bin/fonts/ directory
    os.makedirs(system_fonts, exist_ok=True)
    overwritten = 0
    for root_dir, _dirs, files in os.walk(src_fonts):
        rel = os.path.relpath(root_dir, src_fonts)
        dst_dir = system_fonts if rel == "." else os.path.join(system_fonts, rel)
        os.makedirs(dst_dir, exist_ok=True)
        for fname in files:
            dst_file = os.path.join(dst_dir, fname)
            if os.path.lexists(dst_file):
                overwritten += 1
                if os.path.islink(dst_file):
                    os.unlink(dst_file)
            shutil.copy2(os.path.join(root_dir, fname), dst_file)
            copied += 1

    print(f"[fonts_mod] Copied {copied} font file(s) ({overwritten} overwritten) -> {os.path.relpath(system_fonts, work_dir)}", flush=True)
    return copied


# ---------------------------------------------------------------------------
# 9. Set 1Hz (device_features XML patch)
# ---------------------------------------------------------------------------

def set_1hz(work_dir: str) -> int:
    target_dir = os.path.join(work_dir, "product", "etc", "device_features")
    if not os.path.isdir(target_dir):
        print(f"[set_1hz] Folder not found: {target_dir}")
        return 0

    default_fps_pattern = re.compile(r'(<integer\s+name="defaultFps">)60(</integer>)')
    fps_block_pattern = re.compile(r'(<integer-array\s+name="fpsList">)(.*?)(</integer-array>)', re.DOTALL)
    fps_item_pattern = re.compile(r"<item>\s*(\d+)\s*</item>")
    fps_required = (90, 1)

    def _add_fps_items(match):
        open_tag, body, close_tag = match.group(1), match.group(2), match.group(3)
        existing = [int(v) for v in fps_item_pattern.findall(body)]
        missing = [v for v in fps_required if v not in existing]
        if not missing:
            return match.group(0)
        item_indent_m = re.search(r"\n([ \t]*)<item>", body)
        item_indent = item_indent_m.group(1) if item_indent_m else "        "
        close_indent_m = re.search(r"\n([ \t]*)$", body)
        close_indent = close_indent_m.group(1) if close_indent_m else "    "
        values = existing + missing
        if existing == sorted(existing, reverse=True):
            values = sorted(values, reverse=True)
        items = "".join(f"\n{item_indent}<item>{v}</item>" for v in values)
        return f"{open_tag}{items}\n{close_indent}{close_tag}"

    modified = 0
    for root, _dirs, files in os.walk(target_dir):
        for fname in sorted(files):
            if not fname.lower().endswith(".xml"):
                continue
            fpath = os.path.join(root, fname)
            device_codename = os.path.splitext(fname)[0]
            try:
                content = Path(fpath).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            original = content
            content = fps_block_pattern.sub(_add_fps_items, content)
            list_match = fps_block_pattern.search(content)
            if list_match:
                fps_values = [int(v) for v in fps_item_pattern.findall(list_match.group(2))]
                if fps_values:
                    max_fps = max(fps_values)
                    content = default_fps_pattern.sub(lambda m, v=max_fps: f"{m.group(1)}{v}{m.group(2)}", content)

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
            content = re.sub(r'    <string name="support_virtual_call">.*?</string>\n', "", content)
            lines_missing = [ln for ln in lines_to_ensure if ln not in content]
            if lines_missing:
                insert_text = "".join(f"    {ln}\n" for ln in lines_missing)
                content = re.sub(r"(<features>)", rf"\1\n{insert_text}", content, count=1)

            if content != original:
                Path(fpath).write_text(content, encoding="utf-8", newline="\n")
                modified += 1
                print(f"[set_1hz] Patched {fname}")
    print(f"[set_1hz] Done. Modified {modified} XML file(s).", flush=True)
    return modified


# ---------------------------------------------------------------------------
# 10. Real FPS (SELinux policy patch)
# ---------------------------------------------------------------------------

def real_fps(work_dir: str) -> bool:
    print("[real_fps] Patching SELinux policy for priv_app -> proc_stat/vendor_sysfs_graphics...", flush=True)
    ok = False
    plat_target_line = "(allow priv_app fuse_device (chr_file (read write)))"
    plat_insert_lines = [
        "(allow priv_app proc_stat (file (ioctl read getattr lock map open watch watch_reads)))",
        "(allow priv_app vendor_sysfs_graphics (dir (getattr open search)))",
        "(allow priv_app vendor_sysfs_graphics (file (getattr open read watch watch_reads)))",
        "(allow priv_app vendor_sysfs_graphics (lnk_file (getattr read)))",
    ]
    plat_path = _find_first_by_name(work_dir, "plat_sepolicy.cil")
    if plat_path and _insert_lines_after(
        plat_path,
        plat_target_line,
        plat_insert_lines,
        guard_text="(allow priv_app vendor_sysfs_graphics (file",
    ):
        _normalize_unix_newlines(plat_path)
        print(f"[real_fps] Patched {os.path.relpath(plat_path, work_dir)}")
        ok = True

    vendor_path = _find_first_by_name(work_dir, "vendor_sepolicy.cil")
    if vendor_path:
        content = _read_text(vendor_path, "")
        priv_domains = re.findall(r"\bpriv_app_(\d+(?:_\d+)*)\b", content)
        if priv_domains:
            priv_app_ver = f"priv_app_{max(priv_domains, key=len)}"
            guard_text = f"(allow {priv_app_ver} vendor_sysfs_graphics (lnk_file"
            if guard_text not in content:
                vendor_insert = [
                    f"(allow {priv_app_ver} vendor_sysfs_graphics (dir (open search)))",
                    f"(allow {priv_app_ver} vendor_sysfs_graphics (file (read getattr open)))",
                    f"(allow {priv_app_ver} vendor_sysfs_graphics (lnk_file (read getattr open)))",
                ]
                if content and not content.endswith("\n"):
                    content += "\n"
                content += "\n".join(vendor_insert) + "\n"
                _write_text(vendor_path, content)
                _normalize_unix_newlines(vendor_path)
                print(f"[real_fps] Patched {os.path.relpath(vendor_path, work_dir)} ({priv_app_ver})")
                ok = True
    return ok


# ---------------------------------------------------------------------------
# 11. Fix AdvancedTexture
# ---------------------------------------------------------------------------

def fix_AdvancedTexture(work_dir: str) -> bool:
    bp = os.path.join(work_dir, "product", "etc", "build.prop")
    if not os.path.isfile(bp):
        print(f"[fix_AdvancedTexture] Missing {bp}")
        return False
    content = _read_text(bp, "")
    target_key = "persist.sys.background_blur_supported"
    target_pattern = re.compile(rf"(^|\n)\s*{re.escape(target_key)}\s*=\s*[^\n]*")
    if target_pattern.search(content):
        content = target_pattern.sub(lambda m: f"{m.group(1)}{target_key}=true", content, count=1)
    else:
        if content and not content.endswith("\n"):
            content += "\n"
        content += "persist.sys.background_blur_supported=true\npersist.sys.background_blur_version=2\n"
    for line in ("debug.game.video.speed=true", "debug.game.video.support=true"):
        if line not in content:
            if content and not content.endswith("\n"):
                content += "\n"
            content += line + "\n"
    _write_text(bp, content)
    print("[fix_AdvancedTexture] Patched product/etc/build.prop", flush=True)
    return True


# ---------------------------------------------------------------------------
# 12. Fix NFC (merge product/pangu -> system/)
# ---------------------------------------------------------------------------

def fix_nfc(work_dir: str) -> int:
    pangu_dir = os.path.join(work_dir, "product", "pangu")
    system_dest = os.path.join(work_dir, "system")
    if not os.path.isdir(pangu_dir):
        print("[fix_nfc] product/pangu not found (skipped)")
        return 0
    os.makedirs(system_dest, exist_ok=True)
    moved = 0

    def _merge_move(src: str, dst: str) -> None:
        nonlocal moved
        if os.path.isdir(src) and not os.path.islink(src):
            os.makedirs(dst, exist_ok=True)
            for name in os.listdir(src):
                _merge_move(os.path.join(src, name), os.path.join(dst, name))
            try:
                os.rmdir(src)
            except OSError:
                pass
        else:
            if os.path.lexists(dst):
                os.remove(dst)
            shutil.move(src, dst)
            moved += 1

    for item in os.listdir(pangu_dir):
        _merge_move(os.path.join(pangu_dir, item), os.path.join(system_dest, item))
    try:
        os.rmdir(pangu_dir)
    except OSError:
        pass
    print(f"[fix_nfc] Moved {moved} file(s) from product/pangu -> system/", flush=True)
    return moved


# ---------------------------------------------------------------------------
# 13. Fix Security Theme
# ---------------------------------------------------------------------------

SECURITY_THEME_UNINSTALL_PROP = "ro.miui.support.system.app.uninstall.v2"


def fix_security_theme(work_dir: str) -> bool:
    bp = os.path.join(work_dir, "mi_ext", "etc", "build.prop")
    if not os.path.isfile(bp):
        print(f"[fix_security_theme] Missing {bp} (skipped)")
        return False
    content = _read_text(bp, "")
    pattern = re.compile(rf"^[ \t]*{re.escape(SECURITY_THEME_UNINSTALL_PROP)}[ \t]*=.*(?:\r?\n|\Z)", re.MULTILINE)
    new_content, count = pattern.subn("", content)
    if not count:
        return False
    _write_text(bp, new_content)
    print(f"[fix_security_theme] Removed {count} line(s) of {SECURITY_THEME_UNINSTALL_PROP}", flush=True)
    return True


# ---------------------------------------------------------------------------
# 14. Unlock MEMC FRC
# ---------------------------------------------------------------------------

def Unlock_MEMC_frc(work_dir: str) -> bool:
    bp = os.path.join(work_dir, "vendor", "build.prop")
    if not os.path.isfile(bp):
        print(f"[Unlock_MEMC_frc] Missing {bp} (skipped)")
        return False
    frc_key = "ro.vendor.media.video.frc.support"
    content = _read_text(bp, "")
    if re.search(rf"(^|\n)\s*{re.escape(frc_key)}\s*=", content):
        return False
    if content and not content.endswith("\n"):
        content += "\n"
    content += f"{frc_key}=true\n"
    _write_text(bp, content)
    print(f"[Unlock_MEMC_frc] Added {frc_key}=true -> vendor/build.prop", flush=True)
    return True


# ---------------------------------------------------------------------------
# 15. Auto Prop (append bin/prop/build.prop idempotently)
# ---------------------------------------------------------------------------

DEFAULT_PROP_SOURCE = os.path.join(cwd_path, "bin", "prop", "build.prop")


def auto_prop(work_dir: str, prop_source: str | None = None) -> bool:
    prop_source = prop_source or DEFAULT_PROP_SOURCE
    if not os.path.isfile(prop_source):
        print(f"[auto_prop] Source not found: {prop_source} (skipped)")
        return False
    candidates = (
        os.path.join(work_dir, "system", "system", "build.prop"),
        os.path.join(work_dir, "system", "build.prop"),
    )
    bp = next((c for c in candidates if os.path.isfile(c)), None)
    if bp is None:
        print("[auto_prop] system build.prop not found (skipped)")
        return False

    existing = _read_text(bp, "")
    existing_keys = {
        line.split("=", 1)[0].strip()
        for line in existing.splitlines()
        if line.strip() and not line.strip().startswith("#") and "=" in line
    }
    to_add: list[str] = []
    for raw in _read_text(prop_source, "").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k = s.split("=", 1)[0].strip()
        if k not in existing_keys:
            to_add.append(s)
            existing_keys.add(k)
    if not to_add:
        print("[auto_prop] All properties already present.")
        return True

    if existing and not existing.endswith("\n"):
        existing += "\n"
    _write_text(bp, existing + "\n".join(to_add) + "\n")
    print(f"[auto_prop] Appended {len(to_add)} prop(s) to {os.path.relpath(bp, work_dir)}", flush=True)
    return True


# ---------------------------------------------------------------------------
# Orchestrator (Stage 4.7)
# ---------------------------------------------------------------------------

SYSTEM_MOD_KEYS: tuple[str, ...] = (
    "auto_debloat",
    "auto_move_data_app",
    "auto_copy_gms",
    "auto_copy_lang",
    "auto_copy_q_fix",
    "auto_add_apk",
    "auto_copy_media",
    "fonts_mod",
    "set_1hz",
    "real_fps",
    "fix_AdvancedTexture",
    "fix_nfc",
    "fix_security_theme",
    "Unlock_MEMC_frc",
    "auto_prop",
)

_SYSTEM_MOD_FUNCS = {
    "auto_debloat": debloat_apps,
    "auto_move_data_app": move_data_app_to_priv_app,
    "auto_copy_gms": copy_gms_to_product,
    "auto_copy_lang": copy_lang_to_overlay,
    "auto_copy_q_fix": add_q_fix,
    "auto_add_apk": add_apk,
    "auto_copy_media": copy_media_to_project,
    "fonts_mod": apply_fonts_mod,
    "set_1hz": set_1hz,
    "real_fps": real_fps,
    "fix_AdvancedTexture": fix_AdvancedTexture,
    "fix_nfc": fix_nfc,
    "fix_security_theme": fix_security_theme,
    "Unlock_MEMC_frc": Unlock_MEMC_frc,
    "auto_prop": auto_prop,
}


def run_system_mods(
    source_dir: str | Path,
    enabled_keys: list[str],
    cleanup_heavy_bins: bool = False,
) -> list[str]:
    """Run enabled UR-SOURCE system/partition mods on ``<project_dir>/Source``."""
    ordered = [k for k in SYSTEM_MOD_KEYS if k in set(enabled_keys)]
    if not ordered:
        print("[SKIP] No system mods enabled.", flush=True)
        return []

    src_str = str(Path(source_dir).resolve())
    if not os.path.isdir(src_str):
        raise FileNotFoundError(f"Source directory not found: {src_str}")

    print(f"\n[STAGE 4.7] Applying {len(ordered)} UR-SOURCE system mod(s)...", flush=True)
    applied: list[str] = []
    for key in ordered:
        fn = _SYSTEM_MOD_FUNCS[key]
        print(f"\n--- Running system mod: {key} ---", flush=True)
        fn(src_str)
        applied.append(key)

    if any(k in applied for k in ("auto_copy_gms", "auto_add_apk", "auto_move_data_app", "auto_prop")):
        _relax_privapp_permissions(src_str)

    if cleanup_heavy_bins:
        bin_dir = REPO_ROOT / "bin"
        for heavy in ("App", "gms", "fonts", "media", "overlay_language"):
            p = bin_dir / heavy
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
                print(f"[INFO] Cleaned Release asset dir bin/{heavy}/ to free disk space.", flush=True)

    print("\n=== System Mod Summary ===", flush=True)
    print(f"Applied ({len(applied)}): {', '.join(applied)}", flush=True)
    print("==========================\n", flush=True)
    return applied
