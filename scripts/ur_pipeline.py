#!/usr/bin/env python3
"""Headless pure-UR-SOURCE ROM pipeline (zero patches/mods).

Reproduces UR-SOURCE's exact unpack -> disable vbmeta -> HyperUR_firmware.txt ->
repack partitions -> repack super.img -> flashable directory staging flow
without tkinter or any ROM patches/mods.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
import zipfile
from contextlib import suppress
from pathlib import Path
from typing import Any

# Ensure repo root is importable as ``src.core.*``
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.core import apk_mods, contextpatch, ext4, framework_mods, fspatch, imgextractor, lpunpack, system_mods, utils, vbmeta_pack
from src.core.getsuper import get_super_info
from src.core.payload_extract import extract_partitions_from_payload
from src.core.utils import JsonEdit, Sdat2img, gettype, is_empty_img

# ---------------------------------------------------------------------------
# Constants mirrored from UR-SOURCE/src/tkui/tool.py
# ---------------------------------------------------------------------------

DEVICE_SUPER_SIZE_OVERRIDES: dict[str, int] = {
    "houji": 0x1F0000000,     # Xiaomi 14: 8321499136 bytes (7.75 GiB)
    "shennong": 0x1F0000000,  # Xiaomi 14 Pro: 8321499136 bytes (7.75 GiB)
    "goku": 0x240000000,      # Goku: 9663676416 bytes (9.00 GiB)
}

CONSOLIDATE_EXCLUDE: frozenset[str] = frozenset({
    "mi_ext",
    "odm",
    "product",
    "system",
    "system_dlkm",
    "system_ext",
    "vendor",
    "vendor_dlkm",
})

BUILD_PROP_ODM_KEYS: tuple[str, ...] = (
    "ro.product.odm.brand",
    "ro.product.odm.device",
    "ro.product.odm.model",
    "ro.product.odm.marketname",
    "ro.mi.os.version.incremental",
)

BUILD_PROP_ANDROID_KEYS: tuple[str, ...] = (
    "ro.build.version.release",
    "ro.system.build.version.release",
    "ro.vendor.build.version.release",
)

BUILD_PROP_ALL_KEYS: tuple[str, ...] = BUILD_PROP_ODM_KEYS + BUILD_PROP_ANDROID_KEYS

DEFAULT_SUPER_GROUP = "qti_dynamic_partitions"
DEFAULT_SUPER_SIZE = 9126805504  # ~8.5 GiB


# ---------------------------------------------------------------------------
# Tool binary resolution & command runner
# ---------------------------------------------------------------------------

def get_tool_bin_dir(repo_root: Path | None = None) -> Path:
    root = Path(repo_root) if repo_root else REPO_ROOT
    return root / "bin" / "Linux" / "x86_64"


def resolve_tool_binary(name: str, repo_root: Path | None = None) -> str:
    """Resolve a native tool binary from bin/Linux/x86_64 first, then PATH."""
    candidate = get_tool_bin_dir(repo_root) / name
    if candidate.is_file():
        return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    return name


def run_tool(cmd: list[str], repo_root: Path | None = None, quiet: bool = False) -> int:
    """Execute a tool command, resolving its binary from bin/Linux/x86_64."""
    resolved = [resolve_tool_binary(cmd[0], repo_root), *cmd[1:]]
    env = os.environ.copy()
    bin_dir = str(get_tool_bin_dir(repo_root))
    env["PATH"] = os.pathsep.join([bin_dir, env.get("PATH", "")])
    print(f"[CMD] {' '.join(resolved)}", flush=True)
    if quiet:
        proc = subprocess.run(
            resolved,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )
        if proc.returncode != 0 and proc.stdout:
            print(proc.stdout, flush=True)
        return proc.returncode
    proc = subprocess.run(resolved, env=env)
    return proc.returncode


# ---------------------------------------------------------------------------
# Stage 1 helpers: payload discovery & cleanup
# ---------------------------------------------------------------------------

def find_payload_in_dir(work_dir: str | Path) -> str | None:
    """Locate payload.bin at root or nested inside work_dir."""
    work_dir = str(work_dir)
    candidate = os.path.join(work_dir, "payload.bin")
    if os.path.isfile(candidate):
        return candidate
    for root, _dirs, files in os.walk(work_dir):
        if "payload.bin" in files:
            return os.path.join(root, "payload.bin")
    return None


def strip_to_payload(work_dir: str | Path) -> int:
    """Remove all OTA metadata in work_dir except payload.bin."""
    work_dir = str(work_dir)
    if not work_dir or not os.path.isdir(work_dir):
        return 0
    payload_path = find_payload_in_dir(work_dir)
    if not payload_path:
        return 0
    payload_abs = os.path.abspath(payload_path)
    payload_dir = os.path.abspath(os.path.dirname(payload_path))
    removed = 0
    for entry in os.listdir(work_dir):
        full = os.path.join(work_dir, entry)
        full_abs = os.path.abspath(full)
        if full_abs == payload_abs:
            continue
        if full_abs == payload_dir and payload_dir != os.path.abspath(work_dir):
            continue
        try:
            if os.path.isdir(full):
                shutil.rmtree(full, ignore_errors=True)
            else:
                os.remove(full)
            removed += 1
        except Exception as exc:
            print(f"[WARN] strip_to_payload: failed to remove {full}: {exc}")
    return removed


def extract_rom_archive(
    rom_path: str | Path,
    source_dir: str | Path,
    delete_source_zip: bool = False,
) -> Path:
    """Extract ROM zip into source_dir and unpack payload.bin / super.img / dat.br."""
    rom_path = Path(rom_path)
    source_dir = Path(source_dir)
    source_dir.mkdir(parents=True, exist_ok=True)

    if not rom_path.is_file():
        raise FileNotFoundError(f"ROM file not found: {rom_path}")

    print(f"\n[STAGE 1] Extracting ROM archive: {rom_path}", flush=True)
    t0 = time.time()
    ftype = gettype(str(rom_path))
    if ftype == "zip" or rom_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(rom_path, "r") as zf:
            names = zf.namelist()
            payload_members = [n for n in names if os.path.basename(n) == "payload.bin"]
            if payload_members:
                # Extract only payload.bin directly to save disk space & time
                member = payload_members[0]
                target = source_dir / "payload.bin"
                print(f"[INFO] Found {member} in zip -> extracting to {target}", flush=True)
                with zf.open(member, "r") as src_f, open(target, "wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f, length=1024 * 1024 * 8)
            else:
                print(f"[INFO] No payload.bin in zip; extracting full archive ({len(names)} entries)...", flush=True)
                zf.extractall(source_dir)
    elif ftype == "payload" or rom_path.name == "payload.bin":
        shutil.copy2(rom_path, source_dir / "payload.bin")
    else:
        raise RuntimeError(f"Unsupported ROM archive format ({ftype}): {rom_path}")

    if delete_source_zip and rom_path.is_file():
        try:
            rom_path.unlink()
            print(f"[INFO] Deleted source ROM archive to free disk space: {rom_path.name}", flush=True)
        except OSError as exc:
            print(f"[WARN] Could not delete source ROM archive: {exc}", flush=True)

    # Unpack payload.bin if present
    payload_path = find_payload_in_dir(source_dir)
    if payload_path:
        strip_to_payload(source_dir)
        # Cache super group/size metadata before deleting payload.bin to free ~8 GB
        try:
            info = get_super_info(payload_path)
            if info:
                cfg_dir = source_dir / "config"
                cfg_dir.mkdir(parents=True, exist_ok=True)
                parts_json = JsonEdit(str(cfg_dir / "parts_info"))
                parts_data = parts_json.read()
                parts_data["payload_super_info"] = {
                    "name": info.get("name"),
                    "physical_size": int(info.get("physical_size", DEFAULT_SUPER_SIZE)),
                }
                parts_json.write(parts_data)
                print(
                    f"[INFO] Cached payload super metadata: group={info.get('name')}, "
                    f"size={info.get('physical_size')}",
                    flush=True,
                )
        except Exception as exc:
            print(f"[WARN] Could not cache payload super metadata: {exc}", flush=True)

        print(f"[INFO] Unpacking payload.bin: {payload_path}", flush=True)
        with open(payload_path, "rb") as pf:
            extract_partitions_from_payload(pf, [], str(source_dir), os.cpu_count() or 2)
        try:
            os.remove(payload_path)
            print("[INFO] Deleted payload.bin after extraction to free disk space.", flush=True)
        except OSError as exc:
            print(f"[WARN] Could not delete payload.bin: {exc}", flush=True)
        print(f"[OK] payload.bin extracted in {time.time() - t0:.2f}s", flush=True)
        return source_dir

    # Otherwise handle *.new.dat.br / *.new.dat / super.img
    _unpack_non_payload_sources(source_dir)
    print(f"[OK] ROM archive extracted in {time.time() - t0:.2f}s", flush=True)
    return source_dir


def _unpack_non_payload_sources(source_dir: Path, repo_root: Path | None = None) -> None:
    """Handle super.img and *.new.dat.br / *.new.dat ROMs when payload.bin is absent."""
    # Convert .new.dat.br -> .new.dat -> .img
    for br_file in sorted(source_dir.glob("*.new.dat.br")):
        part = br_file.name[: -len(".new.dat.br")]
        print(f"[INFO] Decompressing {br_file.name}...", flush=True)
        rc = run_tool(["brotli", "-dj", str(br_file)], repo_root=repo_root)
        if rc != 0:
            raise RuntimeError(f"brotli failed for {br_file.name} (exit {rc})")
        dat_file = source_dir / f"{part}.new.dat"
        transfer_file = source_dir / f"{part}.transfer.list"
        img_file = source_dir / f"{part}.img"
        if dat_file.is_file() and transfer_file.is_file():
            Sdat2img(str(transfer_file), str(dat_file), str(img_file))
            dat_file.unlink(missing_ok=True)
            transfer_file.unlink(missing_ok=True)
            (source_dir / f"{part}.patch.dat").unlink(missing_ok=True)

    # Unpack super.img if present
    super_img = source_dir / "super.img"
    if super_img.is_file():
        ftype = gettype(str(super_img))
        if ftype == "sparse":
            print("[INFO] Converting sparse super.img to raw...", flush=True)
            utils.simg2img(str(super_img))
        if gettype(str(super_img)) == "super":
            cfg_dir = source_dir / "config"
            cfg_dir.mkdir(parents=True, exist_ok=True)
            parts_json = JsonEdit(str(cfg_dir / "parts_info"))
            parts_data = parts_json.read()
            parts_data["super_info"] = lpunpack.get_info(str(super_img))
            parts_json.write(parts_data)
            print("[INFO] Unpacking super.img with lpunpack...", flush=True)
            lpunpack.unpack(str(super_img), str(source_dir))
            for entry in list(source_dir.iterdir()):
                if entry.name.endswith("_a.img"):
                    target = source_dir / entry.name.replace("_a.img", ".img")
                    if not target.exists():
                        entry.rename(target)
                elif entry.name.endswith("_b.img") and entry.stat().st_size == 0:
                    entry.unlink(missing_ok=True)
            super_img.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Stage 2: Disable VBMeta & consolidate firmware images into images/
# ---------------------------------------------------------------------------

def disable_vbmeta(source_dir: str | Path) -> str | None:
    """Disable dm-verity/hashtree on vbmeta.img using UR-SOURCE's vbmeta_pack."""
    source_dir = str(source_dir)
    print("\n[STAGE 2] Disabling VBMeta (avbtool --set_hashtree_disabled_flag)...", flush=True)
    stock_vbmeta = os.path.join(source_dir, "vbmeta.img")
    if not os.path.isfile(stock_vbmeta):
        print("[WARN] No vbmeta.img found in Source/, skipping vbmeta_pack.", flush=True)
        return None
    out = vbmeta_pack.pack_vbmeta(stock_vbmeta)
    if not out or not os.path.isfile(out):
        raise RuntimeError(f"vbmeta_pack failed for {stock_vbmeta}")
    print(f"[OK] Patched VBMeta ready: {out}", flush=True)
    return out


def consolidate_to_images(source_dir: str | Path) -> int:
    """Move firmware images from Source/ into sibling <project_root>/images/.

    Matches UR-SOURCE/src/tkui/tool.py::_consolidate_to_images:
    keeps payload.bin and logical partitions (CONSOLIDATE_EXCLUDE) in Source/.
    """
    work_abs = os.path.abspath(str(source_dir))
    if not os.path.isdir(work_abs):
        return 0
    work_basename = os.path.basename(work_abs.rstrip(os.sep))
    if work_basename == "Source":
        target_dir = os.path.join(os.path.dirname(work_abs), "images")
    else:
        target_dir = os.path.join(work_abs, "images")
    os.makedirs(target_dir, exist_ok=True)
    target_abs = os.path.abspath(target_dir)

    moved = 0
    for name in sorted(os.listdir(work_abs)):
        if name.lower() == "payload.bin":
            continue
        base, ext = os.path.splitext(name)
        if ext.lower() == ".img" and base in CONSOLIDATE_EXCLUDE:
            continue
        src = os.path.join(work_abs, name)
        if not os.path.isfile(src) or os.path.abspath(src) == target_abs:
            continue
        dst = os.path.join(target_dir, name)
        if os.path.isfile(dst):
            os.remove(dst)
        shutil.move(src, dst)
        moved += 1

    print(
        f"[OK] Moved {moved} firmware image(s) to {target_dir} "
        f"(kept payload.bin and logical partitions in Source/).",
        flush=True,
    )
    return moved


# ---------------------------------------------------------------------------
# Stage 3: Unpack logical partitions
# ---------------------------------------------------------------------------

def unpack_logical_partitions(source_dir: str | Path, repo_root: Path | None = None) -> dict[str, str]:
    """Unpack remaining logical partition .img files in Source/ and record parts_info."""
    source_path = Path(source_dir)
    cfg_dir = source_path / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    parts_json = JsonEdit(str(cfg_dir / "parts_info"))
    parts_info: dict[str, Any] = parts_json.read()

    img_files = sorted(
        p for p in source_path.iterdir()
        if p.is_file() and p.suffix.lower() == ".img" and p.name != "super.img"
    )
    print(f"\n[STAGE 3] Unpacking {len(img_files)} logical partition(s)...", flush=True)

    unpacked: dict[str, str] = {}
    for img in img_files:
        name = img.stem
        if is_empty_img(str(img)):
            print(f"[SKIP] {img.name} is empty", flush=True)
            continue

        ftype = gettype(str(img))
        if ftype == "sparse":
            print(f"[INFO] Unsparsing {img.name}...", flush=True)
            utils.simg2img(str(img))
            ftype = gettype(str(img))

        print(f"[INFO] Unpacking {img.name} [fs={ftype}]...", flush=True)
        if ftype == "erofs":
            rc = run_tool(
                ["extract.erofs", "-i", str(img), "-o", str(source_path), "-x"],
                repo_root=repo_root,
                quiet=True,
            )
            if rc != 0:
                raise RuntimeError(f"extract.erofs failed for {img.name} (exit {rc})")
        elif ftype == "ext":
            with open(img, "rb+") as fh:
                mount = ext4.Volume(fh).get_mount_point
                if mount[:1] == "/":
                    mount = mount[1:]
                if "/" in mount:
                    mount = mount.split("/")[-1]
                if mount and mount != name and name != "mi_ext":
                    parts_info[mount] = "ext"
            imgextractor.Extractor().main(str(img), str(source_path / name), str(source_path))
        elif ftype == "f2fs":
            rc = run_tool(
                ["imgkit", "unpack", "-i", str(img), "-o", str(source_path)],
                repo_root=repo_root,
                quiet=True,
            )
            if rc != 0:
                raise RuntimeError(f"imgkit unpack failed for {img.name} (exit {rc})")
        else:
            print(f"[SKIP] Unsupported logical partition type for {img.name}: {ftype}", flush=True)
            continue

        extracted_dir = source_path / name
        if not extracted_dir.is_dir():
            raise RuntimeError(f"Expected unpacked directory missing: {extracted_dir}")

        parts_info[name] = ftype
        unpacked[name] = ftype
        # Remove raw .img after successful extraction to reclaim disk space
        img.unlink(missing_ok=True)
        print(f"[OK] Unpacked {name} ({ftype})", flush=True)

    parts_json.write(parts_info)
    print(f"[OK] Unpacked {len(unpacked)} logical partition(s): {', '.join(unpacked.keys())}", flush=True)
    return unpacked


# ---------------------------------------------------------------------------
# Stage 4: Generate HyperUR_firmware.txt & sync ddevice metadata
# ---------------------------------------------------------------------------

def parse_build_prop_file(path: str | Path) -> dict[str, str]:
    props: dict[str, str] = {}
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
                props[key] = value.strip().strip("'").strip('"').strip()
    except OSError:
        return {}
    return props


def collect_build_prop(project_dir: str | Path) -> dict[str, str]:
    """Walk project_dir in sorted order and aggregate build.prop keys (first-write-wins)."""
    aggregated: dict[str, str] = {}
    project_dir = str(project_dir)
    if not project_dir or not os.path.isdir(project_dir):
        return aggregated
    found_any = False
    for root, dirs, files in os.walk(project_dir):
        dirs.sort()
        if "build.prop" not in files:
            continue
        found_any = True
        props = parse_build_prop_file(os.path.join(root, "build.prop"))
        for key in BUILD_PROP_ALL_KEYS:
            if key not in aggregated and props.get(key):
                aggregated[key] = props[key]
    return aggregated if found_any else {}


def write_ur_info_rom(project_dir: str | Path) -> tuple[bool, dict[str, str]]:
    """Write <project_root>/HyperUR_firmware.txt matching UR-SOURCE::_write_ur_info_rom."""
    print("\n[STAGE 4] Generating HyperUR_firmware.txt...", flush=True)
    project_dir = str(project_dir)
    if not project_dir or not os.path.isdir(project_dir):
        print(f"[WARN] write_ur_info_rom: invalid project_dir: {project_dir!r}", flush=True)
        return False, {}

    aggregated = collect_build_prop(project_dir)
    if not aggregated:
        print("[WARN] write_ur_info_rom: no build.prop data found", flush=True)
        return False, {}

    brand = aggregated.get("ro.product.odm.brand", "")
    device = aggregated.get("ro.product.odm.device", "")
    model = aggregated.get("ro.product.odm.model", "")
    marketname = aggregated.get("ro.product.odm.marketname", "")
    mi_incremental = aggregated.get("ro.mi.os.version.incremental", "")
    android_release = (
        aggregated.get("ro.system.build.version.release")
        or aggregated.get("ro.build.version.release")
        or aggregated.get("ro.vendor.build.version.release")
        or ""
    )

    print("[UR_INFO_ROM] Thong tin ROM:", flush=True)
    if brand:
        print(f"    Hang: {brand}", flush=True)
    if device:
        print(f"    Thiet bi: {device}", flush=True)
    if model:
        print(f"    Ma may: {model}", flush=True)
    if marketname:
        print(f"    Ten may: {marketname}", flush=True)
    if mi_incremental:
        print(f"    Phien ban MI: {mi_incremental}", flush=True)
    if android_release:
        print(f"    Phien ban Android: {android_release}", flush=True)

    output_dir = project_dir
    if project_dir.rstrip("/\\").endswith("Source"):
        output_dir = os.path.dirname(project_dir.rstrip("/\\"))

    firmware_info_path = os.path.join(output_dir, "HyperUR_firmware.txt")
    with open(firmware_info_path, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(f"Codename={device}\n")
        fh.write(f"Device name={marketname}\n")
        fh.write(f"MI version={mi_incremental}\n")
        fh.write(f"Android release={android_release}\n")

    print(f"[OK] Wrote {firmware_info_path}", flush=True)
    meta = {
        "brand": brand,
        "device": device,
        "model": model,
        "marketname": marketname,
        "mi_incremental": mi_incremental,
        "android_release": android_release,
    }
    return True, meta


def sync_ddevice_metadata(meta: dict[str, str], repo_root: Path | None = None) -> None:
    """Sync detected metadata into bin/ddevice/*.txt for uploadROM.sh naming."""
    root = Path(repo_root) if repo_root else REPO_ROOT
    ddir = root / "bin" / "ddevice"
    ddir.mkdir(parents=True, exist_ok=True)
    android_ver = (meta.get("android_release") or "").strip()
    if android_ver.endswith(".0"):
        android_ver = android_ver[:-2]
    mapping = {
        "device.txt": (meta.get("device") or "").upper(),
        "os_ver.txt": meta.get("mi_incremental") or "",
        "android_ver.txt": android_ver,
        "androidver.txt": android_ver,
        "rom_code.txt": meta.get("mi_incremental") or "",
    }
    for fname, val in mapping.items():
        if val:
            (ddir / fname).write_text(val + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Stage 5: Repack logical partitions (with fs_config / file_contexts patch + summary)
# ---------------------------------------------------------------------------

def _get_folder_size_ext4(folder: Path) -> int:
    """Compute a safe ext4 image size aligned to 4096 bytes."""
    total = 0
    for root, _dirs, files in os.walk(folder):
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                if not os.path.islink(fpath):
                    total += os.path.getsize(fpath)
            except OSError:
                pass
    # Reserve headroom (~15% + 32 MiB) and align to 4096
    sized = int(total * 1.15) + 32 * 1024 * 1024
    return (sized + 4095) // 4096 * 4096


def repack_logical_partitions(
    source_dir: str | Path,
    output_dir: str | Path,
    compress_format: str = "lz4hc",
    compress_level: int = 9,
    repo_root: Path | None = None,
    cleanup_source: bool = True,
) -> tuple[list[str], list[str]]:
    """Repack every logical partition in Source/config/parts_info into output_dir."""
    source_path = Path(source_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    root = Path(repo_root) if repo_root else REPO_ROOT
    context_rule_file = str(root / "bin" / "context_rules.json")

    parts_dict = JsonEdit(str(source_path / "config" / "parts_info")).read()
    part_names = [
        k for k, v in parts_dict.items()
        if isinstance(v, str) and v in ("erofs", "ext", "f2fs") and (source_path / k).is_dir()
    ]

    print(f"\n[STAGE 5] Repacking {len(part_names)} logical partition(s) (zero patches)...", flush=True)
    utc = int(time.time())
    ok_parts: list[str] = []
    failed_parts: list[str] = []

    for name in part_names:
        fs = parts_dict[name]
        part_dir = str(source_path / name)
        fs_config_path = str(source_path / "config" / f"{name}_fs_config")
        contexts_path = str(source_path / "config" / f"{name}_file_contexts")

        # 1. Patch fs_config
        if os.path.isfile(fs_config_path):
            try:
                fspatch.main(part_dir, fs_config_path)
                utils.remove_duplicate(fs_config_path)
                print(f"[OK] Patched fs_config for {name}", flush=True)
            except Exception as exc:
                print(f"[ERROR] fspatch failed for {name}: {exc}", flush=True)
                failed_parts.append(name)
                continue

        # 2. Patch file_contexts
        if os.path.isfile(contexts_path):
            try:
                contextpatch.main(part_dir, contexts_path, context_rule_file)
                utils.remove_duplicate(contexts_path)
                print(f"[OK] Patched file_contexts for {name}", flush=True)
            except Exception as exc:
                print(f"[ERROR] contextpatch failed for {name}: {exc}", flush=True)
                failed_parts.append(name)
                continue

        # 3. Build partition image matching UR-SOURCE/src/tkui/tool.py
        out_img = str(out_path / f"{name}.img")
        if fs == "erofs":
            extra = f"{compress_format},{compress_level}" if compress_format != "lz4" else compress_format
            cmd = [
                "mkfs.erofs",
                f"-z{extra}",
                "-T", str(utc),
                f"--mount-point=/{name}",
                f"--product-out={source_path}",
                f"--fs-config-file={fs_config_path}",
                f"--file-contexts={contexts_path}",
                out_img,
                f"{part_dir}/",
            ]
            rc = run_tool(cmd, repo_root=root, quiet=True)
        elif fs == "ext":
            size = _get_folder_size_ext4(Path(part_dir))
            cmd = ["make_ext4fs", "-J", "-T", str(utc)]
            if os.path.isfile(contexts_path):
                cmd += ["-S", contexts_path]
            cmd += [
                "-l", str(size),
                "-C", fs_config_path,
                "-L", name,
                "-a", f"/{name}",
                out_img,
                part_dir,
            ]
            rc = run_tool(cmd, repo_root=root, quiet=True)
        elif fs == "f2fs":
            rc = _pack_f2fs(name, source_path, out_path, utc, repo_root=root)
        else:
            print(f"[ERROR] Unsupported fs type '{fs}' for {name}", flush=True)
            failed_parts.append(name)
            continue

        if rc != 0 or not os.path.isfile(out_img) or os.path.getsize(out_img) == 0:
            print(f"[ERROR] Failed to pack {name} ({fs}, exit={rc})", flush=True)
            failed_parts.append(name)
            continue

        size_mb = os.path.getsize(out_img) / (1024 * 1024)
        print(f"[OK] Packed {name}.img ({fs}, {size_mb:.1f} MiB)", flush=True)
        ok_parts.append(name)
        if cleanup_source and os.path.isdir(part_dir):
            shutil.rmtree(part_dir, ignore_errors=True)
            print(f"[INFO] Freed unpacked folder Source/{name}/", flush=True)

    print("\n=== Partition Pack Summary ===", flush=True)
    print(f"Succeeded ({len(ok_parts)}): {', '.join(ok_parts) if ok_parts else 'none'}", flush=True)
    print(f"Failed ({len(failed_parts)}): {', '.join(failed_parts) if failed_parts else 'none'}", flush=True)
    print("==============================\n", flush=True)

    if failed_parts:
        raise RuntimeError(f"Failed to pack partition(s): {', '.join(failed_parts)}")
    return ok_parts, failed_parts


def _pack_f2fs(name: str, source_path: Path, out_path: Path, utc: int, repo_root: Path | None = None) -> int:
    part_dir = source_path / name
    out_img = out_path / f"{name}.img"
    raw_size = _get_folder_size_ext4(part_dir)
    size_f2fs = int(((64 * 1024 * 1024) + raw_size) * 1.15)
    size_f2fs = (size_f2fs + 4095) // 4096 * 4096
    with open(out_img, "wb") as fh:
        fh.truncate(size_f2fs)

    part_uuid = str(uuid.uuid4())
    rc = run_tool(
        [
            "mkfs.f2fs", "-d", "0", "-l", name,
            "-O", "extra_attr,inode_checksum,sb_checksum,compression",
            "-U", part_uuid, "-T", str(utc), str(out_img), "-f",
        ],
        repo_root=repo_root,
        quiet=True,
    )
    if rc != 0:
        return rc

    contexts_path = source_path / "config" / f"{name}_file_contexts"
    line_to_ensure = f"/{name}/{name} u:object_r:system_file:s0\n"
    found = False
    with suppress(FileNotFoundError):
        for line in contexts_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.strip() == line_to_ensure.strip():
                found = True
                break
    if not found:
        with open(contexts_path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(line_to_ensure)

    return run_tool(
        [
            "sload.f2fs", "-d", "0",
            "-C", str(source_path / "config" / f"{name}_fs_config"),
            "-f", str(part_dir),
            "-p", str(out_img),
            "-s", str(contexts_path),
            "-t", f"/{name}",
            "-T", str(utc),
            str(out_img),
        ],
        repo_root=repo_root,
        quiet=True,
    )


# ---------------------------------------------------------------------------
# Stage 6: Repack super.img (mirrors UR-SOURCE::_maybe_auto_pack_super + pack_super)
# ---------------------------------------------------------------------------

def detect_device_codename(project_root: str | Path, source_dir: str | Path | None = None) -> str:
    """Detect device codename from build.prop, HyperUR_firmware.txt, or path."""
    project_root = str(project_root)
    search_dir = str(source_dir) if source_dir else project_root
    props = collect_build_prop(search_dir)
    device = (props.get("ro.product.odm.device") or "").strip().lower()
    if device:
        return device

    for cand in (
        os.path.join(project_root, "HyperUR_firmware.txt"),
        os.path.join(search_dir, "HyperUR_firmware.txt"),
    ):
        if os.path.isfile(cand):
            try:
                with open(cand, "r", encoding="utf-8", errors="ignore") as fh:
                    for line in fh:
                        if line.startswith("Codename="):
                            val = line.split("=", 1)[1].strip().lower()
                            if val:
                                return val
            except OSError:
                pass

    lower_path = project_root.lower()
    for codename in DEVICE_SUPER_SIZE_OVERRIDES:
        if codename in lower_path:
            return codename
    return ""


def resolve_super_config(
    project_root: str | Path,
    source_dir: str | Path,
    part_names: list[str],
    input_dir: str | Path,
) -> tuple[str, int]:
    """Resolve (group_name, super_size) from payload.bin / parts_info + device overrides."""
    group_name = DEFAULT_SUPER_GROUP
    super_size = DEFAULT_SUPER_SIZE

    parts_info_path = os.path.join(str(source_dir), "config", "parts_info")
    cached_payload_info = None
    if os.path.isfile(parts_info_path):
        try:
            cached_payload_info = JsonEdit(parts_info_path).read().get("payload_super_info")
        except Exception:
            cached_payload_info = None

    payload_path = find_payload_in_dir(source_dir)
    if isinstance(cached_payload_info, dict) and cached_payload_info.get("name"):
        group_name = cached_payload_info["name"]
        if cached_payload_info.get("physical_size"):
            super_size = int(cached_payload_info["physical_size"])
        print(f"[INFO] Cached payload super metadata: group={group_name}, size={super_size}", flush=True)
    elif payload_path:
        try:
            info = get_super_info(payload_path)
            if info:
                group_name = info.get("name", group_name)
                super_size = int(info.get("physical_size", super_size))
                print(f"[INFO] payload.bin super metadata: group={group_name}, size={super_size}", flush=True)
        except Exception as exc:
            print(f"[WARN] Failed reading super info from payload.bin: {exc}", flush=True)
    elif os.path.isfile(parts_info_path):
        try:
            data = JsonEdit(parts_info_path).read().get("super_info") or {}
            for blk in data.get("block_devices", []):
                if isinstance(blk.get("size"), int):
                    super_size = blk["size"]
            for grp in data.get("group_table", []):
                gname = grp.get("name")
                if isinstance(gname, str) and gname != "default":
                    group_name = gname
        except Exception as exc:
            print(f"[WARN] Failed reading super_info from parts_info: {exc}", flush=True)

    # Apply device-specific super size override
    codename = detect_device_codename(project_root, source_dir)
    if codename in DEVICE_SUPER_SIZE_OVERRIDES:
        override_size = DEVICE_SUPER_SIZE_OVERRIDES[codename]
        if super_size != override_size:
            print(
                f"[pack_super] Detected {codename}, overriding super size: "
                f"{super_size} -> {override_size} ({hex(override_size)})",
                flush=True,
            )
            super_size = override_size

    # Ensure super_size is large enough for all packed partition images
    total_size = 0
    for part in part_names:
        img_path = os.path.join(str(input_dir), f"{part}.img")
        if os.path.isfile(img_path):
            total_size += os.path.getsize(img_path)

    if total_size > super_size:
        new_size = (int(total_size * 1.1) + 4095) // 4096 * 4096
        print(f"[WARN] Total partition size ({total_size}) > super size ({super_size}); adjusting to {new_size}", flush=True)
        super_size = new_size

    return group_name, super_size


def build_lpmake_command(
    part_list: list[str],
    input_dir: str | Path,
    output_dir: str | Path,
    group_name: str,
    super_size: int,
    super_type: int = 2,
    sparse: bool = True,
    attrib: str = "readonly",
    block_device_name: str = "super",
) -> list[str]:
    """Build exact lpmake argv matching UR-SOURCE/src/tkui/tool.py::pack_super."""
    in_dir = str(input_dir)
    out_dir = str(output_dir)

    clean_parts: list[str] = []
    for part in part_list:
        if part.endswith("_a") or part.endswith("_b"):
            part = part[:-2]
        if part not in clean_parts:
            clean_parts.append(part)

    cmd = ["lpmake", "--metadata-size", "65536", "-super-name", block_device_name, "-metadata-slots"]
    if super_type == 1:
        cmd += ["2", "-device", f"{block_device_name}:{super_size}", "--group", f"{group_name}:{super_size}"]
        for part in clean_parts:
            img_path = os.path.join(in_dir, f"{part}.img")
            cmd += [
                "--partition", f"{part}:{attrib}:{os.path.getsize(img_path)}:{group_name}",
                "--image", f"{part}={img_path}",
            ]
    else:
        cmd += ["3", "-device", f"super:{super_size}", "--group", f"{group_name}_a:{super_size}"]
        for part in clean_parts:
            img_path = os.path.join(in_dir, f"{part}.img")
            cmd += [
                "--partition", f"{part}_a:{attrib}:{os.path.getsize(img_path)}:{group_name}_a",
                "--image", f"{part}_a={img_path}",
            ]
        cmd += ["--group", f"{group_name}_b:{super_size}"]
        for part in clean_parts:
            b_img = os.path.join(in_dir, f"{part}_b.img")
            if os.path.isfile(b_img):
                cmd += [
                    "--partition", f"{part}_b:{attrib}:{os.path.getsize(b_img)}:{group_name}_b",
                    "--image", f"{part}_b={b_img}",
                ]
            else:
                cmd += ["--partition", f"{part}_b:{attrib}:0:{group_name}_b"]
        if super_type == 2:
            cmd += ["--virtual-ab"]

    if sparse:
        cmd += ["--sparse"]
    cmd += ["--out", os.path.join(out_dir, "super.img")]
    return cmd


def repack_super(
    project_root: str | Path,
    source_dir: str | Path,
    output_dir: str | Path,
    repo_root: Path | None = None,
) -> Path:
    """Pack super.img into Output/, clean individual .img files, and rename Output/ -> HyperUR/."""
    print("\n[STAGE 6] Repacking super.img...", flush=True)
    out_path = Path(output_dir)
    available_parts: list[str] = []
    for entry in sorted(out_path.iterdir()):
        if not entry.is_file() or entry.suffix.lower() != ".img" or entry.name == "super.img":
            continue
        if is_empty_img(str(entry)):
            continue
        if gettype(str(entry)) in ("ext", "erofs", "f2fs", "sparse"):
            part_name = entry.stem
            if part_name.endswith("_a") or part_name.endswith("_b"):
                base = part_name[:-2]
                if base not in available_parts:
                    available_parts.append(base)
            else:
                available_parts.append(part_name)

    if not available_parts:
        raise RuntimeError(f"No valid partition images found in {out_path} to pack super.img")

    print(f"[INFO] Found {len(available_parts)} partition(s) for super.img: {', '.join(available_parts)}", flush=True)
    group_name, super_size = resolve_super_config(project_root, source_dir, available_parts, out_path)
    cmd = build_lpmake_command(
        part_list=available_parts,
        input_dir=out_path,
        output_dir=out_path,
        group_name=group_name,
        super_size=super_size,
        super_type=2,
        sparse=True,
        attrib="readonly",
        block_device_name="super",
    )

    rc = run_tool(cmd, repo_root=repo_root)
    super_img = out_path / "super.img"
    if rc != 0 or not super_img.is_file() or super_img.stat().st_size == 0:
        raise RuntimeError(f"lpmake failed to build super.img (exit={rc})")

    size_mb = super_img.stat().st_size / (1024 * 1024)
    print(f"[OK] Built super.img ({size_mb:.1f} MiB)", flush=True)

    # Remove individual partition images in Output/, keeping only super.img
    for item in list(out_path.iterdir()):
        if item.name == "super.img":
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

    # Rename Output/ -> HyperUR/
    hyperur_dir = Path(project_root) / "HyperUR"
    if hyperur_dir.exists():
        shutil.rmtree(hyperur_dir)
    out_path.rename(hyperur_dir)
    final_super = hyperur_dir / "super.img"
    print(f"[OK] Super image staged at: {final_super}", flush=True)
    return final_super


# ---------------------------------------------------------------------------
# Stage 7: Prepare final flashable directory (mirrors _maybe_auto_repack_zip)
# ---------------------------------------------------------------------------

def prepare_flashable_dir(project_root: str | Path, repo_root: Path | None = None) -> Path:
    """Remove images/recovery.img, copy bin/flash/* into project_root, delete Source/."""
    print("\n[STAGE 7] Preparing final flashable directory...", flush=True)
    proj = Path(project_root)
    root = Path(repo_root) if repo_root else REPO_ROOT

    recovery_img = proj / "images" / "recovery.img"
    if recovery_img.is_file():
        recovery_img.unlink()
        print("[OK] Removed images/recovery.img", flush=True)

    flash_src = root / "bin" / "flash"
    if not flash_src.is_dir():
        raise FileNotFoundError(f"Flash template directory missing: {flash_src}")

    for item in sorted(flash_src.iterdir()):
        dst = proj / item.name
        if item.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(item, dst)
            print(f"[OK] Copied folder {item.name}/", flush=True)
        else:
            shutil.copy2(item, dst)
            print(f"[OK] Copied file {item.name}", flush=True)

    cust_root = proj / "cust.img"
    if cust_root.is_file():
        images_dir = proj / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        cust_dst = images_dir / "cust.img"
        if cust_dst.is_file():
            cust_dst.unlink()
        shutil.move(str(cust_root), str(cust_dst))
        print("[OK] Moved cust.img -> images/cust.img", flush=True)

    # Ensure Windows batch scripts keep pure CRLF line endings and executables have +x
    exec_rel_paths = {
        "META-INF/linux/fastboot",
        "META-INF/macos/fastboot",
        "META-INF/com/google/android/update-binary",
        "META-INF/arm64/binary",
        "META-INF/arm64/script",
    }
    for fpath in proj.rglob("*"):
        if not fpath.is_file():
            continue
        suffix = fpath.suffix.lower()
        if suffix in (".bat", ".cmd"):
            raw = fpath.read_bytes()
            fixed = re.sub(rb"(?<!\r)\n", b"\r\n", raw)
            if fixed != raw:
                fpath.write_bytes(fixed)
                print(f"[OK] Normalized CRLF for {fpath.relative_to(proj)}", flush=True)
        rel_posix = fpath.relative_to(proj).as_posix()
        if suffix in (".exe", ".dll", ".bat", ".cmd") or rel_posix in exec_rel_paths:
            try:
                os.chmod(fpath, 0o755)
            except OSError:
                pass

    source_dir = proj / "Source"
    if source_dir.is_dir():
        shutil.rmtree(source_dir)
        print(f"[OK] Removed Source/ directory", flush=True)

    print(f"[OK] Flashable ROM folder ready at: {proj}", flush=True)
    return proj


# ---------------------------------------------------------------------------
# Stage 4.5 / 4.6: UR-SOURCE Framework & APK Mods (config.env driven)
# ---------------------------------------------------------------------------

def _parse_config_env(repo_root: Path | None = None) -> dict[str, str]:
    root = Path(repo_root) if repo_root else REPO_ROOT
    cfg_path = root / "config.env"
    if not cfg_path.is_file():
        return {}
    flags: dict[str, str] = {}
    for raw in cfg_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        flags[key.strip()] = val.strip().lower()
    return flags


def load_framework_mod_config(repo_root: Path | None = None) -> list[str]:
    """Parse ``config.env`` and return the ordered list of enabled framework mods."""
    flags = _parse_config_env(repo_root)
    if flags.get("enable_framework_mods", "false") != "true":
        return []
    return [
        key for key in framework_mods.FRAMEWORK_MOD_KEYS
        if flags.get(key, "false") == "true"
    ]


def load_apk_mod_config(repo_root: Path | None = None) -> dict[str, list[str]]:
    """Parse ``config.env`` and return enabled APK mods grouped by APK."""
    flags = _parse_config_env(repo_root)
    if flags.get("enable_apk_mods", "false") != "true":
        return {
            "systemui": [],
            "settings": [],
            "powerkeeper": [],
            "joyose": [],
            "provision": [],
            "contacts": [],
            "mms": [],
            "plugin": [],
        }

    def _pick(group_flag: str, keys: tuple[str, ...], fallback_flag: str | None = None) -> list[str]:
        val = flags.get(group_flag)
        if val is None and fallback_flag is not None:
            val = flags.get(fallback_flag, "false")
        if val != "true":
            return []
        return [k for k in keys if flags.get(k, "false") == "true"]

    return {
        "systemui": _pick("enable_systemui_mods", apk_mods.SYSTEMUI_MOD_KEYS),
        "settings": _pick("enable_settings_mods", apk_mods.SETTINGS_MOD_KEYS),
        "powerkeeper": _pick("enable_powerkeeper_mods", apk_mods.POWERKEEPER_MOD_KEYS),
        "joyose": _pick("enable_joyose_mods", apk_mods.JOYOSE_MOD_KEYS, fallback_flag="enable_powerkeeper_mods"),
        "provision": _pick("enable_provision_mods", apk_mods.PROVISION_MOD_KEYS),
        "contacts": _pick("enable_contacts_mods", apk_mods.CONTACTS_MOD_KEYS),
        "mms": _pick("enable_mms_mods", apk_mods.MMS_MOD_KEYS),
        "plugin": _pick("enable_plugin_mods", apk_mods.PLUGIN_MOD_KEYS),
    }


def load_system_mod_config(repo_root: Path | None = None) -> list[str]:
    """Parse ``config.env`` and return the ordered list of enabled Stage 4.7 system mods."""
    flags = _parse_config_env(repo_root)
    if flags.get("enable_system_mods", "false") != "true":
        return []
    return [
        key for key in system_mods.SYSTEM_MOD_KEYS
        if flags.get(key, "false") == "true"
    ]


# ---------------------------------------------------------------------------
# End-to-end runner & CLI
# ---------------------------------------------------------------------------

def run_pipeline(
    rom_path: str | Path,
    project_dir: str | Path,
    delete_source_zip: bool = False,
    repo_root: Path | None = None,
    disable_framework_mods: bool = False,
    disable_apk_mods: bool = False,
    disable_system_mods: bool = False,
    cleanup_release_assets: bool = False,
) -> Path:
    proj = Path(project_dir).resolve()
    proj.mkdir(parents=True, exist_ok=True)
    source_dir = proj / "Source"
    output_dir = proj / "Output"
    root = Path(repo_root) if repo_root else REPO_ROOT

    t_start = time.time()
    extract_rom_archive(rom_path, source_dir, delete_source_zip=delete_source_zip)
    disable_vbmeta(source_dir)
    consolidate_to_images(source_dir)
    unpack_logical_partitions(source_dir, repo_root=root)
    ok_info, meta = write_ur_info_rom(source_dir)
    if ok_info:
        sync_ddevice_metadata(meta, repo_root=root)
    if not disable_framework_mods:
        enabled_fw_mods = load_framework_mod_config(repo_root=root)
        if enabled_fw_mods:
            framework_mods.run_framework_mods(proj, enabled_fw_mods)
    if not disable_apk_mods:
        apk_mod_cfg = load_apk_mod_config(repo_root=root)
        if any(apk_mod_cfg.values()):
            apk_mods.run_apk_mods(source_dir, apk_mod_cfg)
    if not disable_system_mods:
        sys_mod_keys = load_system_mod_config(repo_root=root)
        if sys_mod_keys:
            system_mods.run_system_mods(
                source_dir,
                sys_mod_keys,
                cleanup_heavy_bins=cleanup_release_assets,
            )
    repack_logical_partitions(source_dir, output_dir, repo_root=root)
    repack_super(proj, source_dir, output_dir, repo_root=root)
    prepare_flashable_dir(proj, repo_root=root)

    print(f"\n[DONE] UR-SOURCE pipeline finished in {time.time() - t_start:.1f}s -> {proj}", flush=True)
    return proj


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Headless UR-SOURCE ROM unpack/repack pipeline with framework, APK & system mods.")
    parser.add_argument("--rom", required=True, help="Path to stock ROM .zip or payload.bin")
    parser.add_argument("--project-dir", required=True, help="Output project directory (will contain HyperUR/, images/, HyperUR_firmware.txt, flash scripts)")
    parser.add_argument("--delete-source-zip", action="store_true", help="Delete the source ROM zip right after extraction to save disk space")
    parser.add_argument("--disable-framework-mods", action="store_true", help="Skip Stage 4.5 framework mods regardless of config.env")
    parser.add_argument("--disable-apk-mods", action="store_true", help="Skip Stage 4.6 APK mods regardless of config.env")
    parser.add_argument("--disable-system-mods", action="store_true", help="Skip Stage 4.7 system mods regardless of config.env")
    parser.add_argument("--cleanup-release-assets", action="store_true", help="Delete heavy bin/{App,gms,fonts,media,overlay_language} after Stage 4.7 to save CI disk space")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    run_pipeline(
        rom_path=args.rom,
        project_dir=args.project_dir,
        delete_source_zip=args.delete_source_zip,
        disable_framework_mods=args.disable_framework_mods,
        disable_apk_mods=args.disable_apk_mods,
        disable_system_mods=args.disable_system_mods,
        cleanup_release_assets=args.cleanup_release_assets,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
