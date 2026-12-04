#!/usr/bin/env python3
"""Universal AVB Enable + dm-verity Disabled vbmeta patcher using AOSP avbtool."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import struct
import sys
import tempfile
from typing import Callable

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import avbtool  # noqa: E402

DEFAULT_KEY_PATH = SCRIPT_DIR / 'testkey_rsa2048.pem'
DEFAULT_ALGORITHM = 'SHA256_RSA2048'
DEFAULT_PADDING_SIZE = 4096
TOP_LEVEL_VBMETA_NAMES = ('vbmeta.img', 'vbmeta_a.img', 'vbmeta_b.img')
VERIFICATION_DISABLED_FLAG = 0x02

SignatureVerifier = Callable[[avbtool.AvbVBMetaHeader, bytes], bool]


class VbmetaPatchError(RuntimeError):
    """Raised when reading, regenerating, or verifying a vbmeta image fails."""


@dataclass(frozen=True)
class PatchSummary:
    """Result of patching top-level vbmeta images inside an images directory."""

    patched: list[str]
    skipped: list[str]


@dataclass(frozen=True)
class _PatchOptions:
    key_path: Path
    algorithm: str
    padding_size: int
    signature_verifier: SignatureVerifier


@dataclass(frozen=True)
class _VBMetaMetadata:
    header: avbtool.AvbVBMetaHeader
    encoded_descriptors: list[bytes]
    blob: bytes


@contextmanager
def _open_image_handler(image_path: Path):
    """Open an avbtool ImageHandler and ensure its underlying OS file handle closes."""
    handler = avbtool.ImageHandler(str(image_path), read_only=True)
    try:
        yield handler
    finally:
        img_file = getattr(handler, '_image', None)
        if img_file is not None and not img_file.closed:
            img_file.close()


def _read_vbmeta_metadata(image_path: Path, avb: avbtool.Avb) -> _VBMetaMetadata:
    """Parse and validate an existing top-level vbmeta image."""
    if not image_path.is_file():
        raise VbmetaPatchError(f'Missing vbmeta image: {image_path}')
    if image_path.stat().st_size < avbtool.AvbVBMetaHeader.SIZE:
        raise VbmetaPatchError(f'Image smaller than VBMeta header: {image_path}')

    try:
        with _open_image_handler(image_path) as handler:
            footer, header, descriptors, _ = avb._parse_image(handler)
            if footer is not None:
                raise VbmetaPatchError(
                    f'Expected top-level vbmeta without footer, got footer in {image_path}'
                )
            blob_size = (
                header.SIZE
                + header.authentication_data_block_size
                + header.auxiliary_data_block_size
            )
            handler.seek(0)
            blob = handler.read(blob_size)
            encoded_descriptors = sorted(desc.encode() for desc in descriptors)
    except VbmetaPatchError:
        raise
    except (OSError, avbtool.AvbError, LookupError, struct.error, ValueError) as exc:
        raise VbmetaPatchError(f'Failed to parse {image_path}: {exc}') from exc

    if len(blob) != blob_size:
        raise VbmetaPatchError(f'Truncated vbmeta blob in {image_path}')
    return _VBMetaMetadata(
        header=header,
        encoded_descriptors=encoded_descriptors,
        blob=bytes(blob),
    )


def _verify_staged_vbmeta(
    staged_path: Path,
    *,
    avb: avbtool.Avb,
    orig_meta: _VBMetaMetadata,
    opts: _PatchOptions,
) -> None:
    """Verify staged top-level vbmeta header, flags, descriptors, key binding, and signature."""
    if opts.padding_size > 0 and staged_path.stat().st_size % opts.padding_size != 0:
        raise VbmetaPatchError(
            f'Staged image {staged_path} size {staged_path.stat().st_size} '
            f'is not aligned to {opts.padding_size} bytes'
        )

    staged_meta = _read_vbmeta_metadata(staged_path, avb)
    hdr = staged_meta.header
    expected_alg = avbtool.ALGORITHMS[opts.algorithm]

    if hdr.magic != avbtool.AvbVBMetaHeader.MAGIC:
        raise VbmetaPatchError(f'Invalid AVB magic in {staged_path}')
    if hdr.flags != avbtool.AVB_VBMETA_IMAGE_FLAGS_HASHTREE_DISABLED:
        raise VbmetaPatchError(f'Unexpected vbmeta flags {hdr.flags} (expected 1)')
    if hdr.flags & VERIFICATION_DISABLED_FLAG:
        raise VbmetaPatchError('VERIFICATION_DISABLED flag must remain unset')
    if hdr.algorithm_type != expected_alg.algorithm_type:
        raise VbmetaPatchError(
            f'Algorithm type mismatch: got {hdr.algorithm_type}, expected {expected_alg.algorithm_type}'
        )
    if hdr.rollback_index != orig_meta.header.rollback_index:
        raise VbmetaPatchError('Rollback index mismatch in staged vbmeta')
    if hdr.rollback_index_location != orig_meta.header.rollback_index_location:
        raise VbmetaPatchError('Rollback index location mismatch in staged vbmeta')
    if staged_meta.encoded_descriptors != orig_meta.encoded_descriptors:
        raise VbmetaPatchError('Descriptors in staged vbmeta do not match original descriptors')

    try:
        if expected_alg.public_key_num_bytes > 0:
            expected_key_blob = avbtool.RSAPublicKey(str(opts.key_path)).encode()
            key_offset = (
                avbtool.AvbVBMetaHeader.SIZE
                + hdr.authentication_data_block_size
                + hdr.public_key_offset
            )
            embedded_key = staged_meta.blob[key_offset:key_offset + hdr.public_key_size]
            if embedded_key != expected_key_blob:
                raise VbmetaPatchError('Embedded public key does not match signing key')

        verified = opts.signature_verifier(hdr, staged_meta.blob)
    except VbmetaPatchError:
        raise
    except (OSError, avbtool.AvbError, ValueError, RuntimeError) as exc:
        raise VbmetaPatchError(f'VBMeta verification error for {staged_path}: {exc}') from exc

    if not verified:
        raise VbmetaPatchError(f'VBMeta signature verification failed for {staged_path}')


def _generate_staged_vbmeta(
    orig_path: Path,
    staged_path: Path,
    *,
    avb: avbtool.Avb,
    orig_meta: _VBMetaMetadata,
    opts: _PatchOptions,
) -> None:
    """Regenerate a signed hashtree-disabled vbmeta into staged_path and verify it."""
    try:
        with orig_path.open('rb') as orig_f, staged_path.open('wb') as out_f:
            avb.make_vbmeta_image(
                output=out_f,
                chain_partitions=None,
                algorithm_name=opts.algorithm,
                key_path=str(opts.key_path),
                public_key_metadata_path=None,
                rollback_index=orig_meta.header.rollback_index,
                flags=avbtool.AVB_VBMETA_IMAGE_FLAGS_HASHTREE_DISABLED,
                rollback_index_location=orig_meta.header.rollback_index_location,
                props=None,
                props_from_file=None,
                kernel_cmdlines=None,
                setup_rootfs_from_kernel=None,
                include_descriptors_from_image=[orig_f],
                signing_helper=None,
                signing_helper_with_files=None,
                release_string=None,
                append_to_release_string=None,
                print_required_libavb_version=False,
                padding_size=opts.padding_size,
            )
    except (OSError, avbtool.AvbError, LookupError, struct.error, ValueError) as exc:
        raise VbmetaPatchError(f'avbtool failed generating {orig_path.name}: {exc}') from exc

    _verify_staged_vbmeta(staged_path, avb=avb, orig_meta=orig_meta, opts=opts)
    if os.name == 'posix':
        try:
            os.chmod(staged_path, 0o644)
        except OSError as exc:
            raise VbmetaPatchError(f'Failed to chmod {staged_path}: {exc}') from exc


def _build_options(
    key_path: Path | str,
    algorithm: str,
    padding_size: int,
    signature_verifier: SignatureVerifier | None,
) -> _PatchOptions:
    key = Path(key_path)
    if algorithm not in avbtool.ALGORITHMS:
        raise VbmetaPatchError(f'Unsupported AVB algorithm: {algorithm}')
    if avbtool.ALGORITHMS[algorithm].public_key_num_bytes > 0 and not key.is_file():
        raise VbmetaPatchError(f'Signing key not found: {key}')
    return _PatchOptions(
        key_path=key,
        algorithm=algorithm,
        padding_size=padding_size,
        signature_verifier=signature_verifier or avbtool.verify_vbmeta_signature,
    )


def patch_images_dir(
    images_dir: Path | str,
    *,
    key_path: Path | str = DEFAULT_KEY_PATH,
    algorithm: str = DEFAULT_ALGORITHM,
    padding_size: int = DEFAULT_PADDING_SIZE,
    signature_verifier: SignatureVerifier | None = None,
) -> PatchSummary:
    """Patch all existing top-level vbmeta images in images_dir atomically or skip if none exist."""
    base_dir = Path(images_dir)
    if not base_dir.is_dir():
        return PatchSummary(patched=[], skipped=list(TOP_LEVEL_VBMETA_NAMES))

    targets: list[Path] = []
    skipped: list[str] = []
    for name in TOP_LEVEL_VBMETA_NAMES:
        candidate = base_dir / name
        if candidate.is_file():
            targets.append(candidate)
        else:
            skipped.append(name)

    if not targets:
        return PatchSummary(patched=[], skipped=skipped)

    opts = _build_options(key_path, algorithm, padding_size, signature_verifier)
    avb = avbtool.Avb()

    # Stage and verify all present top-level vbmeta images before replacing any target file.
    with tempfile.TemporaryDirectory(dir=base_dir, prefix='.vbmeta_stage_') as tmp:
        staged_pairs: list[tuple[Path, Path]] = []
        for target in targets:
            orig_meta = _read_vbmeta_metadata(target, avb)
            staged = Path(tmp) / target.name
            _generate_staged_vbmeta(target, staged, avb=avb, orig_meta=orig_meta, opts=opts)
            staged_pairs.append((staged, target))

        try:
            for staged, target in staged_pairs:
                os.replace(staged, target)
        except OSError as exc:
            raise VbmetaPatchError(f'Failed replacing vbmeta image: {exc}') from exc

    return PatchSummary(patched=[target.name for target in targets], skipped=skipped)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Regenerate top-level vbmeta images with AVB enabled and dm-verity disabled.'
    )
    parser.add_argument('--images-dir', required=True, help='Directory containing unpacked partition images')
    parser.add_argument('--key', default=str(DEFAULT_KEY_PATH), help='RSA signing key PEM file')
    parser.add_argument('--algorithm', default=DEFAULT_ALGORITHM, help='AVB signing algorithm')
    parser.add_argument('--padding-size', type=int, default=DEFAULT_PADDING_SIZE, help='Output alignment padding')
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        summary = patch_images_dir(
            args.images_dir,
            key_path=args.key,
            algorithm=args.algorithm,
            padding_size=args.padding_size,
        )
    except VbmetaPatchError as exc:
        sys.stderr.write(f'[ERROR] {exc}\n')
        return 1

    if not summary.patched:
        print(f'[INFO] No top-level vbmeta image found in {args.images_dir}; skipping AVB patch')
    else:
        print(f'[INFO] Patched top-level vbmeta (AVB enabled, dm-verity disabled): {", ".join(summary.patched)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
