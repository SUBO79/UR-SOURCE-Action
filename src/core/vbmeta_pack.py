#!/usr/bin/env python3
# Copyright (C) 2022-2026 The MIO-KITCHEN-SOURCE Project
#
# Licensed under the GNU AFFERO GENERAL PUBLIC LICENSE, Version 3.0
"""
vbmeta_pack.py - Auto-generate a patched vbmeta image (similar to
``bin/vbmeta/make_vbmeta.bat``).

The HyperOS / MIUI vbmeta images are usually signed with the OEM keys and
have dm-verity / hashtree enabled. Custom ROM kitchens need to regenerate
a vbmeta image that:

* Inherits the chained partition descriptors from the stock image so that
  boot / vendor_boot / dtbo / etc. verifications remain in place.
* Disables the hashtree flag (``--set_hashtree_disabled_flag``) so that
  modified ``system`` / ``vendor`` images can still boot.
* Re-signs with the bundled test key (``bin/vbmeta/testkey_rsa2048.pem``)
  using SHA256_RSA2048.
* Is padded to ``4096`` bytes for fastboot flashing alignment.

This module wraps Google's ``avbtool.py`` (bundled in ``bin/vbmeta/``) and
uses the bundled ``bin/openssl/openssl.exe`` (with its ``msys-*.dll``
runtime siblings) so that the signing step works without any external
dependency.
"""

import os
import platform
import shutil
import subprocess
import sys
from typing import Optional

# Resolve <project>/bin/vbmeta and <project>/bin/openssl once at import time.
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROG_PATH = os.path.normpath(os.path.abspath(os.path.join(_THIS_DIR, '..', '..')))
_VBMETA_DIR = os.path.join(_PROG_PATH, 'bin', 'vbmeta')
_OPENSSL_DIR = os.path.join(_PROG_PATH, 'bin', 'openssl')

_AVBTOOL_PY = os.path.join(_VBMETA_DIR, 'avbtool.py')
_DEFAULT_KEY = os.path.join(_VBMETA_DIR, 'testkey_rsa2048.pem')


def _build_env() -> dict:
    """Return a copy of ``os.environ`` with the openssl folder on ``PATH``.

    ``avbtool.py`` calls ``openssl`` to sign/verify hashes. On Windows the
    bundled openssl build needs its ``msys-*.dll`` siblings to be reachable,
    so we prepend ``bin/openssl`` to ``PATH``.
    """
    env = os.environ.copy()
    # On Windows, openssl.exe requires the DLLs sitting next to it. Adding
    # the folder to PATH makes both the .exe and its DLLs discoverable.
    paths_to_prepend = []
    if os.path.isdir(_OPENSSL_DIR):
        paths_to_prepend.append(_OPENSSL_DIR)
    if paths_to_prepend:
        env['PATH'] = os.pathsep.join(paths_to_prepend + [env.get('PATH', '')])
    # Force Python to flush prints.
    env['PYTHONIOENCODING'] = 'utf-8'
    return env


def _resolve_key(key: Optional[str]) -> str:
    """Pick a signing key - explicit, default test key, or any bundled PEM."""
    if key and os.path.isfile(key):
        return key
    if os.path.isfile(_DEFAULT_KEY):
        return _DEFAULT_KEY
    # Last resort: pick the first .pem file shipped in bin/vbmeta.
    if os.path.isdir(_VBMETA_DIR):
        for name in os.listdir(_VBMETA_DIR):
            if name.startswith('testkey') and name.endswith('.pem'):
                return os.path.join(_VBMETA_DIR, name)
    raise FileNotFoundError(
        f'No signing key available. Looked in {_short(_VBMETA_DIR)}.'
    )


def _resolve_output(stock_vbmeta: str, output: Optional[str]) -> str:
    """Pick the output path - default to ``vbmeta_hyperur.img`` next to input."""
    if output:
        return output
    base, ext = os.path.splitext(stock_vbmeta)
    return f'{base}_hyperur.img' if not base.endswith('_hyperur') else f'{base}{ext}'


def _short(path: Optional[str], limit: int = 60) -> str:
    """Pretty-print ``path`` for log output.

    Returns just the basename so the auto-pack log stays one-liner even
    when ``settings.path`` points somewhere deep like
    ``.../nezha-ota_full-OS3.0.309.0.WPACNXM-user-16.0-e50c8b894f/Source/vbmeta.img``
    — the parent folder name is implied by context and adds noise.
    """
    if not path:
        return ''
    base = os.path.basename(path) or path
    if len(base) > limit:
        base = base[: limit - 1] + '…'
    return base


# Phase-scoped prefix so a sequence of related lines (vbmeta + consolidate)
# collapses into a single readable block instead of four noisy ones.
_PHASE = ''


def _set_phase(phase: str) -> None:
    """Tag every subsequent ``_stamp``/``_phase_log`` line with ``phase``.

    Used by the auto-pack flow to group vbmeta packing + image consolidation
    under the same banner (``[auto-pack/vbmeta]``). Pass an empty string to
    clear the tag.
    """
    global _PHASE
    _PHASE = phase


def _stamp(prefix: str, msg: str) -> None:
    """Print a single compact ``[prefix] msg`` line.

    Combines the phase tag (set via ``_set_phase``) and the per-step prefix
    into one short label so the auto-pack log stays scannable, e.g.::

        [auto-pack/vbmeta] avbtool SHA256_RSA2048 -> vbmeta_hyperur.img
    """
    tag = f'auto-pack/{prefix}' if _PHASE else prefix
    print(f'[{tag}] {msg}')


def pack_vbmeta(
        stock_vbmeta: str,
        output: Optional[str] = None,
        key: Optional[str] = None,
        algorithm: str = 'SHA256_RSA2048',
        padding_size: int = 4096,
        rollback_index: int = 0,
) -> Optional[str]:
    """Generate a patched ``vbmeta`` image from a stock OEM ``vbmeta.img``.

    Parameters
    ----------
    stock_vbmeta:
        Path to the user-supplied OEM ``vbmeta.img``. The descriptors
        (e.g. chained partitions, hashtree descriptors) are inherited from
        this file.
    output:
        Optional explicit output path. When omitted, defaults to
        ``<stock>_hyperur.img`` next to the input file.
    key:
        Optional override for the signing key. Defaults to the bundled
        ``bin/vbmeta/testkey_rsa2048.pem``.
    algorithm:
        Signing algorithm. Defaults to ``SHA256_RSA2048`` which is what
        the stock ``make_vbmeta.bat`` uses and what stock bootloaders
        accept on the vast majority of devices.
    padding_size:
        Image padding in bytes. Defaults to ``4096`` (one flash block).
    rollback_index:
        Anti-rollback index embedded in the vbmeta. Defaults to 0 which
        disables rollback protection - matching the HyperOS style.

    Returns
    -------
    The path of the generated vbmeta image on success, ``None`` on failure.
    """
    if not stock_vbmeta or not os.path.isfile(stock_vbmeta):
        print(f'[vbmeta_pack] Stock vbmeta not found: {_short(stock_vbmeta)}')
        return None
    if not os.path.isfile(_AVBTOOL_PY):
        print(f'[vbmeta_pack] avbtool.py not found at {_short(_AVBTOOL_PY)}')
        return None
    if platform.system() == 'Windows' and not os.path.isdir(_OPENSSL_DIR):
        print(f'[vbmeta_pack] openssl folder not found at {_short(_OPENSSL_DIR)}')

    try:
        key_path = _resolve_key(key)
    except FileNotFoundError as exc:
        print(f'[vbmeta_pack] {exc}')
        return None

    out_path = _resolve_output(stock_vbmeta, output)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or '.', exist_ok=True)

    # Mirror the call shape of make_vbmeta.bat:
    #   python avbtool.py make_vbmeta_image --output X --algorithm SHA256_RSA2048
    #     --key K --include_descriptors_from_image STOCK --padding_size 4096
    #     --set_hashtree_disabled_flag
    cmd = [
        sys.executable,
        _AVBTOOL_PY,
        'make_vbmeta_image',
        '--output', out_path,
        '--algorithm', algorithm,
        '--key', key_path,
        '--rollback_index', str(rollback_index),
        '--include_descriptors_from_image', stock_vbmeta,
        '--padding_size', str(padding_size),
        '--set_hashtree_disabled_flag',
    ]
    # Compact one-liner: skip the noisy ``python.exe`` and absolute paths and
    # just show the meaningful flags with short paths - the full command is
    # still easy to reproduce by looking at this log.
    _stamp('vbmeta', f'avbtool {algorithm} rollback={rollback_index} pad={padding_size} -> {_short(out_path)}')
    env = _build_env()
    # NOTE: when MIO-KITCHEN wraps ``sys.stdout`` / ``sys.stderr`` (the
    # ``StdoutRedirector`` used by the Tk output panel) those wrappers don't
    # implement ``fileno()``, so passing them directly to ``subprocess.run``
    # blows up with ``'StdoutRedirector' object has no attribute 'fileno'``
    # on Windows because Python tries to inherit the handle. The cleanest
    # fix is to capture the child output into PIPE buffers and replay it
    # through the regular ``print`` mechanism - that way the wrapper picks
    # it up the same way as any other line of output.
    try:
        result = subprocess.run(
            cmd,
            env=env,
            cwd=_VBMETA_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        print(f'[vbmeta_pack] Failed to launch avbtool.py: {exc}')
        return None

    # Stream the captured output line-by-line so the user sees the same
    # progress messages they would get from the .bat version.
    if result.stdout:
        try:
            text = result.stdout.decode('utf-8', errors='replace')
        except (Exception, BaseException):
            text = result.stdout.decode('gbk', errors='replace')
        for line in text.splitlines():
            if line:
                print(line)

    if result.returncode != 0:
        print(f'[vbmeta_pack] avbtool.py exited with status {result.returncode}.')
        return None
    if not os.path.isfile(out_path):
        print('[vbmeta_pack] Output file was not created.')
        return None
    _stamp('vbmeta', f'patched {_short(out_path)}')

    # Promote the patched image in place: drop the original stock vbmeta and
    # rename vbmeta_hyperur.img so the work directory only carries the new
    # image (matching what HyperOS ships on the device). We guard against
    # same-path (no rename needed) and against clobbering a still-present
    # stock file if removal failed.
    try:
        target_path = stock_vbmeta
        if os.path.abspath(out_path) != os.path.abspath(target_path):
            if os.path.isfile(out_path):
                # Remove the stock file first so the rename target is free.
                if os.path.isfile(target_path):
                    os.remove(target_path)
                os.rename(out_path, target_path)
                _stamp('vbmeta', f'replaced {_short(stock_vbmeta)}')
                return target_path
            print('[vbmeta_pack] Rename skipped: source missing.')
            return None
        return out_path
    except (OSError, PermissionError) as exc:
        print(f'[vbmeta_pack] Rename failed: {exc}')
        # Return the original patched path so callers can still use it.
        return out_path


def find_and_pack(work_dir: str, callback=None) -> bool:
    """Convenience helper: scan ``work_dir`` for a vbmeta and patch it.

    Used by the auto-pack flow when a ROM is unpacked - it looks for
    ``vbmeta.img`` (and a couple of common siblings), runs ``pack_vbmeta``
    on the first match, and writes the result next to the source.

    Returns ``True`` when a vbmeta was successfully generated, ``False``
    otherwise (including when no stock vbmeta was found).
    """
    if not work_dir or not os.path.isdir(work_dir):
        return False
    # Search the root first, then one level deep - some ROMs nest vbmeta
    # inside a subfolder right after zip extraction.
    candidates = []
    for name in ('vbmeta.img', 'vbmeta_system.img', 'vbmeta_vendor.img'):
        candidate = os.path.join(work_dir, name)
        if os.path.isfile(candidate):
            candidates.append(candidate)
    if not candidates:
        for root, _, files in os.walk(work_dir):
            for name in files:
                if name == 'vbmeta.img':
                    candidates.append(os.path.join(root, name))
                    break
            if candidates:
                break
    if not candidates:
        return False
    stock = candidates[0]
    try:
        result_path = pack_vbmeta(stock)
    except Exception as exc:
        print(f'[vbmeta_pack] Unexpected error: {exc}')
        return False
    if not result_path:
        return False
    if callback is not None:
        try:
            callback(result_path)
        except (Exception, BaseException):
            pass
    return True


__all__ = ['pack_vbmeta', 'find_and_pack']
