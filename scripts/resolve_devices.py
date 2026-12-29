#!/usr/bin/env python3
"""Resolve Xiaomi OTA URLs from device.txt for GitHub Actions build-all matrix.

Also updates build_all_state.json from completed GitHub Actions job results so
subsequent runs only build devices with new ROM versions (unless --force is set).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

_device_json_cache: dict[str, dict[str, Any] | None] = {}
_device_json_cache_lock = threading.Lock()

HYPEROS_FANS_URLS = (
    "https://data.hyperos.fans/devices/{device}.json",
    "https://raw.githubusercontent.com/HegeKen/HyperData/main/devices/{device}.json",
)
ALIYUN_SGP_MIRROR = "https://bkt-sgp-miui-ota-update-alisgp.oss-ap-southeast-1.aliyuncs.com"
NON_STABLE_IDTAGS = frozenset({"CnOB", "Beta", "Dev", "CnOD", "EPSTD", "ADPC", "ADPG"})

REGION_ALIASES: dict[str, str] = {
    "cn": "CHINA",
    "china": "CHINA",
    "eea": "EUROPE",
    "eu": "EUROPE",
    "europe": "EUROPE",
    "global": "GLOBAL",
    "mi": "GLOBAL",
    "in": "INDIA",
    "india": "INDIA",
    "id": "INDONESIA",
    "indonesia": "INDONESIA",
    "ru": "RUSSIA",
    "russia": "RUSSIA",
    "tw": "TAIWAN",
    "taiwan": "TAIWAN",
    "tr": "TURKEY",
    "turkey": "TURKEY",
    "jp": "JAPAN",
    "japan": "JAPAN",
    "kr": "KOREA",
    "korea": "KOREA",
}

REGION_SUFFIX_MAP: list[tuple[str, str]] = [
    ("_eea_global", "EUROPE"),
    ("_in_global", "INDIA"),
    ("_id_global", "INDONESIA"),
    ("_ru_global", "RUSSIA"),
    ("_tw_global", "TAIWAN"),
    ("_tr_global", "TURKEY"),
    ("_jp_global", "JAPAN"),
    ("_kr_global", "KOREA"),
    ("_dc_global", "GLOBAL (DC)"),
    ("_lm_global", "LATIN AMERICA"),
    ("_global", "GLOBAL"),
]


def normalize_android_major(value: str | None) -> str | None:
    if not value:
        return None
    s = value.strip().lower()
    m = re.fullmatch(r"(?:android|a)?\s*(\d{1,2})(?:\.\d+)?", s)
    if not m:
        return None
    num = int(m.group(1))
    return str(num) if 10 <= num <= 30 else None


def version_sort_key(version: str) -> tuple[int, tuple[int, ...]]:
    is_hyperos = 1 if version.upper().startswith("OS") else 0
    nums = tuple(int(n) for n in re.findall(r"\d+", version))
    return (is_hyperos, nums)


def branch_region(branch: dict[str, Any], fallback_code: str) -> str:
    zone = str(branch.get("zone") or "")
    bcode = str(branch.get("branchCode") or fallback_code).lower()
    if zone == "1" or bcode == fallback_code.lower():
        return "CHINA"
    for suffix, label in REGION_SUFFIX_MAP:
        if bcode.endswith(suffix):
            return label
    reg_code = str(branch.get("region") or "").lower()
    return REGION_ALIASES.get(reg_code, reg_code.upper() or "GLOBAL")


def parse_device_file(path: Path, filter_devices: str = "") -> list[dict[str, str | None]]:
    if not path.is_file():
        raise FileNotFoundError(f"Device list not found: {path}")

    allow_set: set[str] = set()
    if filter_devices.strip():
        for tok in re.split(r"[\s,;]+", filter_devices.strip()):
            if tok.strip():
                allow_set.add(tok.strip().lower())

    entries: list[dict[str, str | None]] = []
    seen: set[tuple[str, str | None, str]] = set()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("==="):
            continue
        if "|" in line:
            line = line.split("|", 1)[0].strip()
        tokens = line.split()
        if not tokens:
            continue
        model = tokens[0].strip().lower()
        if allow_set and model not in allow_set:
            continue
        androids: list[str] = []
        region = "CHINA"
        for raw_tok in tokens[1:]:
            for tok in raw_tok.split(","):
                tok = tok.strip()
                if not tok:
                    continue
                and_m = normalize_android_major(tok)
                if and_m:
                    if and_m not in androids:
                        androids.append(and_m)
                    continue
                low = tok.lower()
                if low in REGION_ALIASES:
                    region = REGION_ALIASES[low]

        targets: list[str | None] = list(androids) if androids else [None]
        for android_major in targets:
            key = (model, android_major, region)
            if key in seen:
                continue
            seen.add(key)
            entries.append({"model": model, "android": android_major, "region": region})
    return entries


def state_key(model: str, android_major: str | None, region: str) -> str:
    return f"{model.lower()}:{android_major or 'latest'}:{region.upper()}"


def fetch_device_json(codename: str) -> dict[str, Any] | None:
    cache_key = codename.lower()
    with _device_json_cache_lock:
        if cache_key in _device_json_cache:
            return _device_json_cache[cache_key]

    safe_dev = urllib.parse.quote(cache_key, safe="")
    result: dict[str, Any] | None = None
    for tmpl in HYPEROS_FANS_URLS:
        url = tmpl.format(device=safe_dev)
        req = urllib.request.Request(url, headers={"User-Agent": "UR-SOURCE-Action-Batch/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            if isinstance(data, dict) and data.get("branches"):
                result = data
                break
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                continue
        except Exception:
            continue

    with _device_json_cache_lock:
        _device_json_cache[cache_key] = result
    return result


def resolve_latest_rom(
    model: str,
    android_major: str | None = None,
    region: str = "CHINA",
    device_data: dict[str, Any] | None = None,
) -> dict[str, str] | None:
    data = device_data if device_data is not None else fetch_device_json(model)
    if not data:
        return None

    target_region = REGION_ALIASES.get(region.lower(), region.upper())
    best_ver = ""
    best_url = ""
    best_android = ""

    for br in data.get("branches") or []:
        if not isinstance(br, dict):
            continue
        if str(br.get("idtag") or "") in NON_STABLE_IDTAGS:
            continue
        if branch_region(br, model) != target_region:
            continue
        roms = br.get("roms") or {}
        if not isinstance(roms, dict):
            continue
        for ver_key, rinfo in roms.items():
            if not isinstance(rinfo, dict):
                continue
            filename = str(rinfo.get("recovery") or "").strip()
            if not filename:
                continue
            rom_and = str(rinfo.get("android") or "")
            if android_major and normalize_android_major(rom_and) != android_major:
                continue
            os_ver = str(rinfo.get("os") or ver_key).strip()
            if not best_ver or version_sort_key(os_ver) > version_sort_key(best_ver):
                best_ver = os_ver
                best_android = rom_and
                if filename.startswith(("http://", "https://")):
                    path = urllib.parse.urlsplit(filename).path.lstrip("/")
                    best_url = f"{ALIYUN_SGP_MIRROR}/{path}"
                else:
                    best_url = f"{ALIYUN_SGP_MIRROR}/{os_ver}/{filename.lstrip('/')}"

    if not best_ver or not best_url:
        return None
    return {
        "model": model.lower(),
        "android": android_major or (normalize_android_major(best_android) or ""),
        "region": target_region,
        "version": best_ver,
        "url": best_url,
    }


def load_state(path: Path | None) -> dict[str, dict[str, str]]:
    if not path or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(path: Path, state: dict[str, dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def build_matrix(
    entries: list[dict[str, str | None]],
    state: dict[str, dict[str, str]],
    force: bool = False,
    limit: int = 0,
    resolver=resolve_latest_rom,
) -> dict[str, Any]:
    def _one(entry: dict[str, str | None]):
        model = str(entry["model"])
        android_major = entry["android"]
        region = str(entry["region"] or "CHINA")
        try:
            res = resolver(model, android_major=android_major, region=region)
            return entry, res, None if res else f"No {region} ROM found for {model} A{android_major or 'latest'}"
        except Exception as exc:
            return entry, None, str(exc)

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        resolved = list(ex.map(_one, entries))

    pending: list[dict[str, str]] = []
    up_to_date: list[str] = []
    errors: list[str] = []

    for entry, pkg, err in resolved:
        model = str(entry["model"])
        android_major = entry["android"]
        region = str(entry["region"] or "CHINA")
        if err or not pkg:
            errors.append(f"{model}: {err}")
            continue
        key = state_key(model, android_major, region)
        prev_ver = str((state.get(key) or {}).get("version") or "")
        if not force and prev_ver and prev_ver == pkg["version"]:
            up_to_date.append(model)
            continue
        pending.append(pkg)

    total_pending = len(pending)
    if limit > 0:
        pending = pending[:limit]

    return {
        "matrix": pending,
        "count": len(pending),
        "total_pending": total_pending,
        "up_to_date": up_to_date,
        "errors": errors,
    }


def record_successful_jobs(
    matrix_items: list[dict[str, str]],
    jobs: list[dict[str, Any]],
    state: dict[str, dict[str, str]],
) -> dict[str, Any]:
    succeeded: list[str] = []
    failed: list[str] = []
    cancelled: list[str] = []

    for item in matrix_items:
        model = str(item.get("model") or "")
        version = str(item.get("version") or "")
        android_m = str(item.get("android") or "")
        region = str(item.get("region") or "CHINA")
        url = str(item.get("url") or "")
        marker = f"Build {model} ({version})"

        matched = [
            j for j in jobs
            if isinstance(j, dict) and marker in str(j.get("name") or "")
        ]
        if not matched:
            continue

        conclusions = [str(j.get("conclusion") or "").lower() for j in matched]
        if conclusions and all(c == "success" for c in conclusions):
            succeeded.append(f"{model} ({version})")
            state[state_key(model, android_m or None, region)] = {
                "model": model,
                "android": android_m,
                "region": region,
                "version": version,
                "url": url,
                "built_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            }
        elif any(c == "cancelled" for c in conclusions):
            cancelled.append(f"{model} ({version})")
        else:
            failed.append(f"{model} ({version})")

    return {
        "succeeded": succeeded,
        "failed": failed,
        "cancelled": cancelled,
        "state": state,
    }


def write_github_output(values: dict[str, str]) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if not gh_out:
        return
    with open(gh_out, "a", encoding="utf-8") as fh:
        for key, val in values.items():
            if "\n" in val:
                delim = "UR_EOF_MARKER"
                fh.write(f"{key}<<{delim}\n{val}\n{delim}\n")
            else:
                fh.write(f"{key}={val}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve device.txt for GitHub Actions build-all matrix.")
    parser.add_argument("--device-file", default="device.txt", help="Path to device.txt")
    parser.add_argument("--state-file", default="build_all_state.json", help="Path to build_all_state.json")
    parser.add_argument("--devices", default="", help="Optional comma/space separated codename subset")
    parser.add_argument("--force", action="store_true", help="Ignore previous build state and rebuild all")
    parser.add_argument("--limit", type=int, default=0, help="Optional max devices to include (0 = unlimited)")
    parser.add_argument("--record-state", action="store_true", help="Update state-file from --matrix-file & --jobs-file")
    parser.add_argument("--matrix-file", default="", help="JSON file containing matrix items (for --record-state)")
    parser.add_argument("--jobs-file", default="", help="JSON file containing GitHub run jobs (for --record-state)")
    args = parser.parse_args()

    state_path = Path(args.state_file)
    if args.record_state:
        matrix_items = json.loads(Path(args.matrix_file).read_text(encoding="utf-8"))
        jobs_payload = json.loads(Path(args.jobs_file).read_text(encoding="utf-8"))
        jobs = jobs_payload.get("jobs", jobs_payload) if isinstance(jobs_payload, dict) else jobs_payload
        state = load_state(state_path)
        res = record_successful_jobs(matrix_items, jobs, state)
        save_state(state_path, res["state"])
        summary = (
            f"succeeded={len(res['succeeded'])}, failed={len(res['failed'])}, "
            f"cancelled={len(res['cancelled'])}, total_tracked={len(res['state'])}"
        )
        print(f"[STATE] {summary}")
        write_github_output(
            {
                "succeeded_count": str(len(res["succeeded"])),
                "failed_count": str(len(res["failed"])),
                "cancelled_count": str(len(res["cancelled"])),
                "succeeded_list": ", ".join(res["succeeded"][:20]),
                "failed_list": ", ".join(res["failed"][:20]),
            }
        )
        return 0

    entries = parse_device_file(Path(args.device_file), filter_devices=args.devices)
    state = load_state(state_path)
    result = build_matrix(entries, state, force=args.force, limit=max(0, args.limit))

    matrix_json = json.dumps(result["matrix"], ensure_ascii=False, separators=(",", ":"))
    print(
        f"[PREPARE] devices={len(entries)}, to_build={result['count']} "
        f"(total_pending={result['total_pending']}), up_to_date={len(result['up_to_date'])}, "
        f"errors={len(result['errors'])}"
    )
    if result["errors"]:
        print("[WARN] Unresolved devices:", "; ".join(result["errors"]))

    write_github_output(
        {
            "matrix": matrix_json,
            "count": str(result["count"]),
            "total_pending": str(result["total_pending"]),
            "up_to_date_count": str(len(result["up_to_date"])),
            "error_count": str(len(result["errors"])),
        }
    )
    if not os.environ.get("GITHUB_OUTPUT"):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
