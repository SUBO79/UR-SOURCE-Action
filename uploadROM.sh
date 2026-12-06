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
if [[ -z "$base_rom_code" || "$base_rom_code" == "Unknown" ]]; then
    base_rom_code=$(cat "$work_dir/bin/ddevice/rom_code.txt" 2>/dev/null || echo "Unknown")
fi
rom_os=$(cat "$work_dir/bin/ddevice/rom_os.txt" 2>/dev/null || echo "HyperOS")
device_code=$(cat "$work_dir/bin/ddevice/device_code.txt" 2>/dev/null || echo "Unknown")
if [[ -z "$device_code" || "$device_code" == "Unknown" || "$device_code" == "YourDevice" ]]; then
    device_code=$(cat "$work_dir/bin/ddevice/device.txt" 2>/dev/null || echo "$device_code")
fi

android_ver=$(tr -d '\r\n ' < "$work_dir/bin/ddevice/android_ver.txt" 2>/dev/null || true)
if [[ -z "$android_ver" ]]; then
    android_ver=$(tr -d '\r\n ' < "$work_dir/bin/ddevice/androidver.txt" 2>/dev/null || true)
fi
if [[ -z "$android_ver" && -f "$work_dir/build/rom/HyperUR_firmware.txt" ]]; then
    android_ver=$(grep '^Android release=' "$work_dir/build/rom/HyperUR_firmware.txt" | head -n 1 | cut -d '=' -f 2 | tr -d '\r\n ' || true)
fi
android_ver="${android_ver%.0}"
if [[ -z "$android_ver" && "$base_rom_code" =~ \.([A-Z])[A-Z]{6}$ ]]; then
    case "${BASH_REMATCH[1]}" in
        W) android_ver="16" ;;
        V) android_ver="15" ;;
        U) android_ver="14" ;;
        T) android_ver="13" ;;
        S) android_ver="12" ;;
        R) android_ver="11" ;;
    esac
fi
[[ -z "$android_ver" ]] && android_ver="Unknown"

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
final_name="HyperUR_${device_code}_${base_rom_code}_${android_ver}_${current_date}.zip"
output_file="$work_dir/out/${final_name}"
rm -f "$output_file"

repack "Zipping flashable ROM package from $stage_dir -> $final_name"
find "$stage_dir" -exec touch -t 200901010000.00 {} + 2>/dev/null || true
pushd "$stage_dir" >/dev/null || exit 1
zip -r -X "$output_file" ./*
popd >/dev/null || exit 1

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

upload "HyperUR ${final_name} (${build_type}) for ${device_code} finished!"
