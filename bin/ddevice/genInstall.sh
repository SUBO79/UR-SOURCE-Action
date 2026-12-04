#!/bin/bash
work_dir=$(pwd)
source $work_dir/functions.sh

# Load device information
device_code=$(cat $work_dir/bin/ddevice/device_code.txt 2>/dev/null)
# device_f is the real ro.product.device codename - for xiaomi.eu packages
# device_code is only the retail name (HMK80Ultra, MI15, ...).
codename=$(cat $work_dir/bin/ddevice/device_f.txt 2>/dev/null)

# Xiaomi ROMs declare supported devices in product/etc/device_features/<codename>.xml
# (MTK HyperOS) or product/etc/device_feature/<codename>.xml; each *.xml stem is a valid
# codename and a ROM built for several devices carries several files. Prefer those over
# the single device_f codename and emit one field per codename: "Codename" for the first,
# then "Codename2", "Codename3", ... until the list is exhausted. The build's own
# device_f codename leads when it is among the XMLs. Generic images (ossi, qssi, ...)
# are not device names and stay excluded.
df_codenames=()
for feature_dir in \
    "$work_dir/build/baserom/images/product/etc/device_features" \
    "$work_dir/build/baserom/images/product/etc/device_feature"; do
    [[ -d "$feature_dir" ]] || continue
    found=()
    for feature_file in "$feature_dir"/*.xml; do
        [[ -f "$feature_file" ]] || continue
        stem=$(basename "$feature_file" .xml)
        [[ "$stem" == "*" ]] && continue   # glob did not expand
        case "$stem" in
            qssi|ossi|mssi|missi|generic|mainline|default|common|generic_*|aosp_*) continue ;;
        esac
        found+=("$stem")
    done
    if [[ ${#found[@]} -gt 0 ]]; then
        # Unique, build's own codename first, then the rest in name order.
        ordered=()
        for stem in "${found[@]}"; do
            [[ "$stem" == "$codename" ]] && ordered+=("$stem")
        done
        for stem in "${found[@]}"; do
            [[ "$stem" != "$codename" ]] && ordered+=("$stem")
        done
        df_codenames=("${ordered[@]}")
        break
    fi
done

if [[ ${#df_codenames[@]} -gt 0 ]]; then
    codename="${df_codenames[0]}"
    echo "device_features codename(s): ${df_codenames[*]}"
fi

# JSON fields: Codename, Codename2, Codename3, ... until every codename is listed.
codename_fields=$(printf '        "Codename": "%s"' "${codename:-${device_code}}")
for ((i = 1; i < ${#df_codenames[@]}; i++)); do
    codename_fields+=$(printf ',\n        "Codename%d": "%s"' "$((i + 1))" "${df_codenames[$i]}")
done
name=$(cat $work_dir/bin/ddevice/name_devices.txt 2>/dev/null)
rom_os=$(cat $work_dir/bin/ddevice/rom_os.txt 2>/dev/null)
base_rom_code=$(cat $work_dir/bin/ddevice/base_rom_code.txt 2>/dev/null)
regionTYPE=$(cat $work_dir/bin/ddevice/device_type.txt 2>/dev/null)
AndroidVer=$(cat $work_dir/bin/ddevice/androidver.txt 2>/dev/null)
starxVER=$(cat $work_dir/Version 2>/dev/null)
build_date=$(date +"%Y-%m-%d")

# If device_code is empty, fallback to unknown
if [ -z "$device_code" ]; then
    device_code="unknown"
fi

# Define output file
OUTPUT_FILE="$work_dir/bin/script2flash/${device_code}.install"

# Format ROM Type (e.g. OS3 -> HyperOS)
if [[ "$rom_os" == *"OS"* ]]; then
    rom_type="HyperOS"
else
    rom_type="MIUI"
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

cat <<EOF > "$OUTPUT_FILE"
{
    "Devices": {
        "Name": "${name:-Unknown}",
        "Brand": "Xiaomi",
${codename_fields}
    },
    "ROM": {
        "Type": "${rom_type}",
        "Version": "${base_rom_code:-Unknown}",
        "Region": "${regionTYPE:-Unknown}",
        "Android": "${AndroidVer:-Unknown}"
    },
    "ToolBuild": {
        "Version": "${starxVER:-1.0}",
        "BuildDate": "${build_date}",
        "Author": "${builder_name:-Usagi}",
        "BuildType": "${build_type}-Release"
    },
    "Directory": {
        "Firmware": "images",
        "System": "super"
    }
}
EOF

echo "Generated $OUTPUT_FILE"
