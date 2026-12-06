#!/bin/bash
set -euo pipefail

work_dir=$(pwd)
source "$work_dir/functions.sh"

if [[ "${1:-}" == "setup" ]]; then
    gh_token="${2:-}"
    gh_repo="${3:-}"
    rclone_token_path="${4:-}"
    if [[ -z "$gh_token" || -z "$gh_repo" || -z "$rclone_token_path" ]]; then
        info "Google Drive secrets not set (GH_TOKEN/GH_REPO/RCLONE_TOKEN_PATH); skipping token download."
        exit 0
    fi

    curl -fsSL -o "$work_dir/rclone.conf" \
        -H "Authorization: token $gh_token" \
        -H "Accept: application/vnd.github.v3.raw" \
        "https://api.github.com/repos/$gh_repo/contents/$rclone_token_path" || {
        warn "Could not download rclone.conf from $gh_repo; Drive upload will be skipped if token.pickle is also missing."
    }

    token_dir=$(dirname "$rclone_token_path")
    if [[ "$token_dir" == "." ]]; then
        token_path="token.pickle"
    else
        token_path="$token_dir/token.pickle"
    fi

    curl -fsSL -o "$work_dir/token.pickle" \
        -H "Authorization: token $gh_token" \
        -H "Accept: application/vnd.github.v3.raw" \
        "https://api.github.com/repos/$gh_repo/contents/$token_path" || {
        warn "Could not download token.pickle from $gh_repo; Drive upload will be skipped."
    }
    exit 0
fi

base_rom_code=$(cat "$work_dir/bin/ddevice/base_rom_code.txt" 2>/dev/null || echo "Unknown")
rom_os=$(cat "$work_dir/bin/ddevice/rom_os.txt" 2>/dev/null || echo "HyperOS")
device_code=$(cat "$work_dir/bin/ddevice/device_code.txt" 2>/dev/null || echo "Unknown")
polyxver="$(cat "$work_dir/Version" 2>/dev/null || echo '1.0')"

if [[ $(git branch --show-current 2>/dev/null || echo "main") == "beta" ]]; then
    status="Development"
else
    status="Official"
fi

if [[ "$rom_os" == "MIUI" ]]; then
    os_type="MIUI"
else
    os_type="HyperOS"
fi

fw_mods_on=$(config_flag enable_framework_mods)
apk_mods_on=$(config_flag enable_apk_mods)
sys_mods_on=$(config_flag enable_system_mods)
if [[ "$fw_mods_on" == "true" && "$apk_mods_on" == "true" && "$sys_mods_on" == "true" ]]; then
    build_type="Full"
elif [[ "$fw_mods_on" != "true" && "$apk_mods_on" != "true" && "$sys_mods_on" != "true" ]]; then
    build_type="PureStock"
else
    build_type="CustomMod"
fi
current_date=$(date +"%d%m%Y")

stage_dir="$work_dir/build/rom"
if [[ ! -d "$stage_dir" || ! -f "$stage_dir/HyperUR/super.img" ]]; then
    error "Built ROM directory missing or incomplete: $stage_dir (expected HyperUR/super.img)"
    exit 1
fi

mkdir -p "$work_dir/out"
raw_zip="$work_dir/out/${os_type}_${device_code}_${base_rom_code}.zip"
rm -f "$raw_zip"

repack "Zipping flashable ROM package from $stage_dir"
find "$stage_dir" -exec touch -t 200901010000.00 {} + 2>/dev/null || true
pushd "$stage_dir" >/dev/null || exit 1
zip -r -X "$raw_zip" ./*
popd >/dev/null || exit 1

hash=$(md5sum "$raw_zip" | head -c 5)
final_name="HyperUR_${polyxver}_${device_code}_${base_rom_code}_${hash}_${status}_${current_date}_${build_type}.zip"
output_file="$work_dir/out/${final_name}"
mv "$raw_zip" "$output_file"

echo "$final_name" > "$work_dir/bin/ddevice/output_zip.txt"
repack "Build completed: $output_file"

upload_gdrive=$(config_flag upload_gdrive)
folder_id="${GDRIVE_FOLDER_ID:-$(config_flag gdrive_folder_id)}"
[[ "$folder_id" == "false" ]] && folder_id=""
if [[ "$rom_os" =~ ^OS[0-9]+$ || "$rom_os" == "MIUI" ]]; then
    os_folder="$rom_os"
elif [[ "$base_rom_code" =~ ^(OS[0-9]+) ]]; then
    os_folder="${BASH_REMATCH[1]}"
else
    os_folder="$rom_os"
fi
drive_target_path="${device_code}/${os_folder}/"

if [[ "$upload_gdrive" == "true" && -s "$work_dir/token.pickle" && -n "$folder_id" ]]; then
    upload "Uploading to Google Drive (${drive_target_path})..."
    python3 "$work_dir/upload_rom_api.py" "$output_file" \
        --folder_id "$folder_id" \
        --path "$drive_target_path" \
        --share \
        --link_out "$work_dir/bin/ddevice/gdrive_link.txt" || {
        error "Error uploading file to Google Drive"
        exit 1
    }
    upload "Cleaning build & output workspace..."
    rm -rf "$work_dir/out" "$work_dir/build"
else
    info "Google Drive upload skipped (upload_gdrive=${upload_gdrive}, token_present=$( [[ -s "$work_dir/token.pickle" ]] && echo yes || echo no ), folder_id_set=$( [[ -n "$folder_id" ]] && echo yes || echo no ))."
    info "Built ROM archive kept at: $output_file"
    rm -rf "$work_dir/build"
fi

upload "HyperUR ${os_type}_${polyxver} (${build_type}) for ${device_code} finished!"
