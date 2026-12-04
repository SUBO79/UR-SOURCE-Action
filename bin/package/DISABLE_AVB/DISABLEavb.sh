#!/bin/bash
work_dir=$(pwd)
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$work_dir/functions.sh"

images_dir="$work_dir/build/baserom/images"
if [ ! -d "$images_dir" ]; then
    warn "Images directory not found ($images_dir), skipping universal vbmeta patch"
    exit 0
fi

info "Patching top-level vbmeta (AVB Enable + dm-verity Disabled)"
if ! python3 "$script_dir/patch_vbmeta.py" \
    --images-dir "$images_dir" \
    --key "$script_dir/testkey_rsa2048.pem"; then
    error "Universal vbmeta patch failed"
    exit 1
fi
