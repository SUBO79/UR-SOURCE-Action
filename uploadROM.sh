#!/bin/bash
set -o pipefail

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

base_rom_code=$(cat "$work_dir/bin/ddevice/base_rom_code.txt")
rom_os=$(cat "$work_dir/bin/ddevice/rom_os.txt")
device_code=$(cat "$work_dir/bin/ddevice/device_code.txt")
baserom_type=$(cat "$work_dir/bin/ddevice/romtype.txt")

polyxver="$(cat "$work_dir/Version" 2>/dev/null || echo '1.0')"
if [[ $(git branch --show-current 2>/dev/null) == "beta" ]]; then
    status="Development"
else
    status="Official"
fi

if [[ "$rom_os" == "MIUI" ]]; then
    os_type="MIUI"
    uploaddir="MIUI"
else
    os_type="HyperOS"
    uploaddir="HyperOS"
fi

install_mods=$(config_flag install_mods)
install_toolbox=$(config_flag install_toolbox)
if [[ "$install_mods" == "true" && "$install_toolbox" == "true" ]]; then
    build_type="Full"
elif [[ "$install_mods" == "true" && "$install_toolbox" != "true" ]]; then
    build_type="NoToolbox"
elif [[ "$install_mods" != "true" && "$install_toolbox" == "true" ]]; then
    build_type="NoMods"
else
    build_type="PureStock"
fi
current_date=$(date +"%d%m%Y")

repack "Generating flashing script and ZIP package"
stage_dir="$work_dir/out/${os_type}_${device_code}_${base_rom_code}"
mkdir -p "$stage_dir/images" "$stage_dir/super"

if [[ ${baserom_type} == 'payload' || ${baserom_type} == 'eu' ]]; then
    mv -f "$work_dir/build/baserom/images/super.img" "$stage_dir/super/"
    mv -f "$work_dir/build/baserom/images/"*.img "$stage_dir/images/" 2>/dev/null || true
elif [[ ${baserom_type} == 'br' ]]; then
    mv -f "$work_dir/build/baserom/firmware-update/"* "$stage_dir/images/" 2>/dev/null || true
    mv -f "$work_dir/build/baserom/images/super.img" "$stage_dir/super/"
fi

if [[ ! -f "$stage_dir/images/cust.img" ]]; then
    cp -rf "$work_dir/bin/script2flash/cust.img" "$stage_dir/images/" 2>/dev/null || true
fi
cp -rf "$work_dir/bin/script2flash/"*.install "$stage_dir/" 2>/dev/null || true

find "$stage_dir" -exec touch -t 200901010000.00 {} + 2>/dev/null || true
pushd "$stage_dir" >/dev/null || exit 1
zip -r "${os_type}_${device_code}_${base_rom_code}.zip" ./*
mv "${os_type}_${device_code}_${base_rom_code}.zip" "$work_dir/out/"
popd >/dev/null || exit 1
rm -rf "$stage_dir"

raw_zip="$work_dir/out/${os_type}_${device_code}_${base_rom_code}.zip"
hash=$(md5sum "$raw_zip" | head -c 5)
final_name="HyperUR_${polyxver}_${device_code}_${base_rom_code}_${hash}_${status}_${current_date}_${build_type}.zip"
output_file="$work_dir/out/${final_name}"
mv "$raw_zip" "$output_file"

echo "$final_name" > "$work_dir/bin/ddevice/output_zip.txt"
repack "Build completed: $output_file"

upload_gdrive=$(config_flag upload_gdrive)
folder_id="${GDRIVE_FOLDER_ID:-$(config_flag gdrive_folder_id)}"
[[ "$folder_id" == "false" ]] && folder_id=""
gdrive_subdir="${GDRIVE_ROOT_SUBDIR:-$(config_flag gdrive_root_subdir)}"
if [[ -z "$gdrive_subdir" || "$gdrive_subdir" == "false" ]]; then
    gdrive_subdir="USAGI"
fi
gdrive_subdir="${gdrive_subdir#/}"
gdrive_subdir="${gdrive_subdir%/}"
drive_target_path="${gdrive_subdir}/${uploaddir}/${polyxver}/${device_code}/"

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

upload "HyperUR ${os_type}_${polyxver} for ${device_code} finished!"
