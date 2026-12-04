#!/bin/bash
set -o pipefail

baserom="${1:-}"
repo_name="${2:-}"
prefix_id="${3:-xiaomi}"
export builder_name="${4:-}"
builder_id="${5:-}"

if [[ -z "$baserom" ]]; then
    echo "[ERROR] - Usage: bash build.sh <ROM_URL_OR_FILE> [repo_name] [prefix_id] [builder_name] [builder_id]"
    exit 1
fi

work_dir=$(pwd)
tools_dir="$work_dir/bin/$(uname)/$(uname -m)"
export PATH="$tools_dir:$PATH"
chmod +x "${work_dir}/bin/"*.sh "${work_dir}/bin/ddevice/"*.sh "${work_dir}/bin/package/DISABLE_AVB/"*.sh 2>/dev/null || true
chmod +x "${work_dir}/bin/Linux/x86_64/"* 2>/dev/null || true
source "$work_dir/functions.sh"

check unzip aria2c 7z zip java zipalign python3 zstd bc xmlstarlet aapt

rm -rf "$work_dir/out"
rm -rf "$work_dir/build"

python3 "$work_dir/notify.py" download "$repo_name" "$baserom" "$prefix_id" "$builder_name" "$builder_id"
source "$work_dir/bin/ddevice/getROM.sh" "$baserom"

python3 "$work_dir/notify.py" unpack "$repo_name" "$baserom" "$prefix_id" "$builder_name" "$builder_id"
is_base_rom_eu=false
if unzip -Z1 "$baserom" | grep -qE '(^|/)payload\.bin$'; then
    baserom_type="payload"
    echo "$baserom_type" > "$work_dir/bin/ddevice/romtype.txt"
    unpack "Found payload.bin file"
    super_list="vendor mi_ext odm odm_dlkm system system_dlkm vendor_dlkm product product_dlkm system_ext mi_product"
    unpack "ROM validation passed."
elif unzip -Z1 "$baserom" | grep -q "br$"; then
    baserom_type="br"
    echo "$baserom_type" > "$work_dir/bin/ddevice/romtype.txt"
    super_list="system vendor product odm system_ext mi_ext"
    unpack "Found brotli (*.new.dat.br) ROM"
    unpack "ROM validation passed."
elif unzip -Z1 "$baserom" | grep -qE '(^|/)super\.img(\.[0-9]+)?$'; then
    baserom_type="eu"
    echo "$baserom_type" > "$work_dir/bin/ddevice/romtype.txt"
    unpack "Found images/super.img* files (xiaomi.eu style ROM)"
    is_base_rom_eu=true
    unpack "ROM validation passed."
else
    error "Unpack failed: unsupported ROM archive format [$baserom]"
    exit 1
fi

rm -rf app tmp config build/baserom/
find . -maxdepth 1 -type d -name 'miui_*' -exec rm -rf {} + 2>/dev/null || true

unpack "Files cleaned up."
mkdir -p build/baserom/images/

# Extract partition containers
if [[ ${baserom_type} == 'payload' ]]; then
    unpack "Extracting payload.bin..."
    unzip "$baserom" payload.bin -d build/baserom >/dev/null 2>&1 || { error "Extracting payload.bin error"; exit 1; }
    unpack "File payload.bin extracted."
elif [[ ${baserom_type} == 'br' ]]; then
    unpack "Extracting *.new.dat.br..."
    unzip "$baserom" -d build/baserom >/dev/null 2>&1 || { error "Extracting new.dat.br error"; exit 1; }
    unpack "File new.dat.br extracted."
elif [[ ${is_base_rom_eu} == true ]]; then
    python3 "$work_dir/bin/rom_archive.py" stage "$baserom" build/baserom || { error "Extracting Xiaomi.eu image ZIP failed"; exit 1; }
fi

if [[ ${baserom_type} == 'payload' ]]; then
    unpack "Unpacking payload.bin"
    payload-extract extract -o build/baserom/images/ build/baserom/payload.bin >/dev/null 2>&1 || { error "Unpacking payload.bin failed"; exit 1; }
elif [[ ${baserom_type} == 'br' ]]; then
    super_list=$(grep "add " build/baserom/dynamic_partitions_op_list | awk '{ print $2 }')
    unpack "Unpacking new.dat.br"
    for brotlipart in ${super_list}; do
        brotli -d "build/baserom/$brotlipart.new.dat.br" >/dev/null 2>&1
        python3 "$work_dir/bin/Linux/x86_64/sdat2img.py" \
            "build/baserom/$brotlipart.transfer.list" \
            "build/baserom/$brotlipart.new.dat" \
            "build/baserom/images/$brotlipart.img" >/dev/null 2>&1
        rm -rf "build/baserom/$brotlipart.new.dat"* "build/baserom/$brotlipart.transfer.list" "build/baserom/$brotlipart.patch."*
    done
elif [[ ${is_base_rom_eu} == true ]]; then
    unpack "Reading Xiaomi.eu sparse super and logical partitions"
    python3 "$work_dir/bin/rom_archive.py" expand build/baserom || { error "Unpacking Xiaomi.eu super failed; refusing to patch an incomplete ROM"; exit 1; }
    super_list=$(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["partitions"]))' build/baserom/archive-report.json) || exit 1
    eu_super_size=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["super_size"])' build/baserom/archive-report.json) || exit 1
    echo "$eu_super_size" > "$work_dir/bin/ddevice/superSize.txt"
    unpack "Super partition size read from BASEROM: ${eu_super_size}"
fi

# Extract logical partition images
for part in ${super_list}; do
    if [[ -f "$work_dir/build/baserom/images/${part}.img" ]]; then
        extract_partition "$work_dir/build/baserom/images/${part}.img" "$work_dir/build/baserom/images" || exit 1
    fi
done

validate_rom_tree "$work_dir/build/baserom/images" || exit 1

if [[ "$DEVICE_TYPE" == 'EU' ]]; then
    eu_device=$(rom_device_codename "$work_dir/build/baserom/images")
    if [[ -n $eu_device ]]; then
        info "EU-derived ROM: codename resolved to [${eu_device}]"
        device_f=$eu_device
    else
        warn "EU-derived ROM: could not read codename from build.prop, keeping [${device_f}]"
    fi
fi
echo "$device_f" > "$work_dir/bin/ddevice/device_f.txt"
echo "$device_f" > "$work_dir/bin/script2flash/META-INF/CNAME"

rm -rf config
if [[ -f "$work_dir/${baserom}" ]]; then
    rm -rf "$work_dir/${baserom}"
elif [[ -f "$work_dir/${baserom}.zip" ]]; then
    rm -rf "$work_dir/${baserom}.zip"
fi
rm -rf build/baserom/payload.bin build/baserom/images/super.img

mods "Gathering Device Information"
bash "$work_dir/bin/ddevice/fetchINFO.sh" || exit 1

python3 "$work_dir/notify.py" build "$repo_name" "$baserom" "$prefix_id" "$builder_name" "$builder_id"

# Hydrate deduplicated UR-SOURCE App assets & download >90MB GMS APKs if needed
insmod=$(config_flag install_mods)
instoolbox=$(config_flag install_toolbox)
insgms=$(config_flag install_gms)
insfonts=$(config_flag install_fonts)
region_type=$(cat "$work_dir/bin/ddevice/device_type.txt" 2>/dev/null || echo "China")

export INSTALL_MODS="$insmod"
export INSTALL_TOOLBOX="$instoolbox"
export INSTALL_GMS="$insgms"
export INSTALL_FONTS="$insfonts"

if [[ "$insmod" == "true" ]]; then
    mods "Preparing deduplicated UR-SOURCE assets"
    prepare_args=(--repo-root "$work_dir" --hydrate-app)
    if [[ "$insgms" == "true" && "$region_type" == "China" ]]; then
        gms_base_url="${GMS_ASSETS_BASE_URL:-$(config_flag gms_assets_base_url)}"
        if [[ -n "$gms_base_url" && "$gms_base_url" != "false" ]]; then
            prepare_args+=(--fetch-gms --gms-base-url "$gms_base_url" --region "$region_type")
        else
            prepare_args+=(--fetch-gms --region "$region_type")
        fi
    fi
    python3 "$work_dir/scripts/prepare_assets.py" "${prepare_args[@]}" || {
        error "Preparing UR-SOURCE assets failed"
        exit 1
    }
fi

mods "Running UR-SOURCE headless mods"
python3 "$work_dir/scripts/run_ur_mods.py" \
    --repo-root "$work_dir" \
    --rom-dir "$work_dir/build/baserom/images" \
    --region "$region_type" || {
    error "UR-SOURCE mod pipeline failed"
    exit 1
}

if ! bash "$work_dir/bin/package/DISABLE_AVB/DISABLEavb.sh"; then
    error "DISABLE_AVB failed; aborting build"
    exit 1
fi

find "$work_dir/build/baserom/images/" -exec touch -t 200901010000.00 {} + 2>/dev/null || true
mods "Build and mod stage completed"
