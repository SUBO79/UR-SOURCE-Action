#!/bin/bash
set -euo pipefail

work_dir=$(pwd)
source "$work_dir/functions.sh"

input_rom="${1:-}"
if [[ -z "$input_rom" ]]; then
    error "Usage: bash build.sh <rom_url_or_local_zip>"
    exit 1
fi

# 1. Download ROM using nothingsvn's getROM.sh
bash "$work_dir/bin/ddevice/getROM.sh" "$input_rom"

# Locate the downloaded/local ROM archive
if [[ -f "$input_rom" ]]; then
    rom_file="$input_rom"
else
    url_clean="${input_rom%%\?*}"
    url_clean="${url_clean%%#*}"
    url_clean="${url_clean%/}"
    cand_name=$(basename "$url_clean")
    if [[ "$cand_name" == "download" ]]; then
        url_clean="${url_clean%/download}"
        cand_name=$(basename "$url_clean")
    fi
    if [[ -f "$work_dir/$cand_name" ]]; then
        rom_file="$work_dir/$cand_name"
    else
        rom_file=$(ls -t "$work_dir"/*.zip 2>/dev/null | head -n 1 || true)
    fi
fi

if [[ -z "${rom_file:-}" || ! -f "$rom_file" ]]; then
    error "Could not locate downloaded ROM archive."
    exit 1
fi

info "Using ROM archive: $rom_file"

# 2. Run pure UR-SOURCE unpack -> disable vbmeta -> HyperUR_firmware.txt -> repack -> super.img -> flashable layout
project_dir="$work_dir/build/rom"
rm -rf "$project_dir"
mkdir -p "$project_dir"

chmod +x "$work_dir/bin/Linux/x86_64/"* 2>/dev/null || true

extra_args=()
if [[ "${CLEANUP_RELEASE_ASSETS:-false}" == "true" ]]; then
    extra_args+=(--cleanup-release-assets)
fi

python3 "$work_dir/scripts/ur_pipeline.py" \
    --rom "$rom_file" \
    --project-dir "$project_dir" \
    --delete-source-zip \
    "${extra_args[@]}"

info "Pure UR-SOURCE build finished -> $project_dir"
