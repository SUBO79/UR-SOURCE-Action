#!/usr/bin/env python3
"""Prepare large or deduplicated UR-SOURCE assets before running mods.

1. --hydrate-app: materialize ``bin/App/{OS2_15,OS3_15,OS3_16}`` from
   ``bin/App/_store`` using ``bin/App/manifest.json`` (hardlink or copy).
2. --fetch-gms: download >90MB GMS APKs listed in ``bin/external_gms.json``
   from GitHub Releases (or ``GMS_ASSETS_BASE_URL``) when building a China ROM
   with GMS enabled.
3. --cleanup-app: remove materialized ``bin/App/OS*`` folders.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def hydrate_app(repo_root: str, verify_sha: bool = False) -> int:
    app_root = os.path.join(repo_root, 'bin', 'App')
    manifest_path = os.path.join(app_root, 'manifest.json')
    if not os.path.isfile(manifest_path):
        print(f'[prepare_assets] manifest.json not found: {manifest_path}')
        return 1

    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    store_dir = os.path.join(app_root, manifest.get('store_dir', '_store'))
    entries = manifest.get('entries', [])
    linked = 0
    copied = 0
    skipped = 0

    for entry in entries:
        rel_path = entry['path']
        store_name = entry['store']
        expected_size = int(entry.get('size', -1))
        expected_sha = entry.get('sha256', '')

        src = os.path.join(store_dir, store_name)
        dst = os.path.join(app_root, *rel_path.split('/'))
        if not os.path.isfile(src):
            print(f'[prepare_assets] ERROR missing store object: {src}')
            return 1

        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isfile(dst):
            same_size = expected_size < 0 or os.path.getsize(dst) == expected_size
            same_sha = (not verify_sha) or (not expected_sha) or (_sha256_file(dst) == expected_sha)
            if same_size and same_sha:
                skipped += 1
                continue
            os.remove(dst)

        try:
            os.link(src, dst)
            linked += 1
        except OSError:
            shutil.copy2(src, dst)
            copied += 1

        if verify_sha and expected_sha:
            actual = _sha256_file(dst)
            if actual != expected_sha:
                print(f'[prepare_assets] ERROR SHA-256 mismatch on {rel_path}')
                return 1

    print(
        f'[prepare_assets] Hydrated bin/App: {len(entries)} entries '
        f'(hardlinked={linked}, copied={copied}, existing={skipped})'
    )
    return 0


def cleanup_app(repo_root: str) -> int:
    app_root = os.path.join(repo_root, 'bin', 'App')
    removed = 0
    for name in os.listdir(app_root) if os.path.isdir(app_root) else ():
        if name.startswith('OS'):
            p = os.path.join(app_root, name)
            if os.path.isdir(p):
                shutil.rmtree(p)
                removed += 1
    print(f'[prepare_assets] Cleaned up {removed} materialized bin/App/OS* directory(ies)')
    return 0


def _download_file(url: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp_dst = dst + '.part'
    if os.path.exists(tmp_dst):
        os.remove(tmp_dst)

    if not url.startswith('file://'):
        aria2c = shutil.which('aria2c')
        if aria2c:
            cmd = [
                aria2c,
                '--allow-overwrite=true',
                '--auto-file-renaming=false',
                '--max-tries=5',
                '--retry-wait=5',
                '-s8',
                '-x8',
                '-d', os.path.dirname(tmp_dst),
                '-o', os.path.basename(tmp_dst),
                url,
            ]
            res = subprocess.run(cmd, check=False)
            if res.returncode == 0 and os.path.isfile(tmp_dst):
                os.replace(tmp_dst, dst)
                return

        curl = shutil.which('curl')
        if curl:
            res = subprocess.run(
                [curl, '-fL', '--retry', '5', '--retry-delay', '5', '-o', tmp_dst, url],
                check=False,
            )
            if res.returncode == 0 and os.path.isfile(tmp_dst):
                os.replace(tmp_dst, dst)
                return

    urllib.request.urlretrieve(url, tmp_dst)
    os.replace(tmp_dst, dst)


def _is_valid_gms_apk(path: str, item: dict) -> tuple[bool, str]:
    if not os.path.isfile(path):
        return False, 'file missing'
    actual_size = os.path.getsize(path)
    min_size = int(item.get('min_size', 1024 * 1024))
    if actual_size < min_size:
        return False, f'size {actual_size} is smaller than min_size {min_size}'
    strict_size = item.get('strict_size')
    if strict_size is not None and actual_size != int(strict_size):
        return False, f'expected strict_size {int(strict_size)}, got {actual_size}'
    expected_sha = (item.get('sha256') or '').strip().lower()
    if expected_sha:
        actual_sha = _sha256_file(path).lower()
        if actual_sha != expected_sha:
            return False, f'sha256 mismatch (expected {expected_sha}, got {actual_sha})'
    if not zipfile.is_zipfile(path):
        return False, 'not a valid APK/ZIP archive'
    return True, ''


def fetch_gms(repo_root: str, base_url: str | None = None, region: str = 'China', force: bool = False) -> int:
    if not force and region and region != 'China':
        print(f'[prepare_assets] Region={region} (non-China): skipping external GMS fetch')
        return 0

    cfg_path = os.path.join(repo_root, 'bin', 'external_gms.json')
    if not os.path.isfile(cfg_path):
        print(f'[prepare_assets] external_gms.json not found: {cfg_path}')
        return 0

    with open(cfg_path, 'r', encoding='utf-8') as f:
        cfg = json.load(f)

    resolved_base = (
        (base_url or '').strip()
        or os.environ.get('GMS_ASSETS_BASE_URL', '').strip()
        or cfg.get('default_base_url', '').strip()
    ).rstrip('/')

    if not resolved_base:
        print('[prepare_assets] ERROR: GMS_ASSETS_BASE_URL is empty and no default_base_url configured')
        return 1

    for item in cfg.get('files', []):
        rel = item['path']
        asset_name = item['asset_name']
        dst = os.path.join(repo_root, *rel.split('/'))
        valid_existing, _ = _is_valid_gms_apk(dst, item)
        if valid_existing:
            print(f'[prepare_assets] GMS asset already present: {rel}')
            continue
        url = f'{resolved_base}/{asset_name}'
        print(f'[prepare_assets] Downloading {asset_name} -> {rel} ...')
        try:
            _download_file(url, dst)
        except Exception as exc:
            print(f'[prepare_assets] ERROR downloading {url}: {exc}')
            return 1
        ok, reason = _is_valid_gms_apk(dst, item)
        if not ok:
            print(f'[prepare_assets] ERROR invalid downloaded file for {rel}: {reason}')
            if os.path.lexists(dst):
                os.remove(dst)
            return 1
        actual_size = os.path.getsize(dst)
        print(f'[prepare_assets] Downloaded {rel} ({actual_size / (1024 * 1024):.1f} MB)')
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description='Prepare UR-SOURCE assets for ROM build')
    parser.add_argument('--repo-root', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument('--hydrate-app', action='store_true')
    parser.add_argument('--verify-sha', action='store_true')
    parser.add_argument('--cleanup-app', action='store_true')
    parser.add_argument('--fetch-gms', action='store_true')
    parser.add_argument('--gms-base-url', default='')
    parser.add_argument('--region', default='China')
    parser.add_argument('--force-gms', action='store_true')
    args = parser.parse_args()

    rc = 0
    if args.hydrate_app:
        rc = hydrate_app(args.repo_root, verify_sha=args.verify_sha)
        if rc != 0:
            return rc
    if args.fetch_gms:
        rc = fetch_gms(
            args.repo_root,
            base_url=args.gms_base_url,
            region=args.region,
            force=args.force_gms,
        )
        if rc != 0:
            return rc
    if args.cleanup_app:
        rc = cleanup_app(args.repo_root)
    return rc


if __name__ == '__main__':
    sys.exit(main())
