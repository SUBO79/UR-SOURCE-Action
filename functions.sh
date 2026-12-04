#!/bin/bash
WORK_DIR=$(pwd)

# Explicit environment flags take precedence over the CI snapshot and defaults.
config_flag() {
    local key="$1"
    local env_name="${key^^}"
    local value="${!env_name:-}"
    local root="${work_dir:-$WORK_DIR}"
    local config
    if [[ -z $value ]]; then
        for config in "$root/bin/ddevice/requested_build_flags.env" "$root/config.env"; do
            [[ -r $config ]] || continue
            value=$(awk -v key="$key" 'index($0, key "=") == 1 {
                value = substr($0, length(key) + 2)
                gsub(/[[:space:]]/, "", value)
                print value
                exit
            }' "$config")
            [[ -z $value ]] || break
        done
    fi
    printf '%s\n' "${value:-false}"
}

mods() {
    if [ "$#" -eq 1 ] ; then
        echo -e [MODS] - $1
    else
        echo "Usage: mods <string>"
    fi
}

info() {
    if [ "$#" -eq 1 ] ; then
        echo -e [INFO] - $1
    else
        echo "Usage: info <string>"
    fi
}

warn() {
    if [ "$#" -eq 1 ] ; then
        echo -e [WARN] - $1
    else
        echo "Usage: warn <string>"
    fi
}

error() {
    if [ "$#" -eq 1 ] ; then
        echo -e [ERROR] - $1
    else
        echo "Usage: error <string>"
    fi
}

unpack() {
    if [ "$#" -eq 1 ] ; then
        echo -e [UNPACK] - $1
    else
        echo "Usage: unpack <string>"
    fi
}

unpack_erofs() {
    if [ "$#" -eq 1 ] ; then
        echo -e [UNPACK - EROFS] - $1
    else
        echo "Usage: unpack_erofs <string>"
    fi
}

unpack_ext() {
    if [ "$#" -eq 1 ] ; then
        echo -e [UNPACK - EXT4] - $1
    else
        echo "Usage: unpack_ext <string>"
    fi
}

repack() {
    if [ "$#" -eq 1 ] ; then
        echo -e [REPACK] - $1
    else
        echo "Usage: repack <string>"
    fi
}

upload() {
    if [ "$#" -eq 1 ] ; then
        echo -e [UPLOADING] - $1
    else
        echo "Usage: upload <string>"
    fi
}

patch() {
    if [ "$#" -eq 1 ] ; then
        echo -e [PATCH] - $1
    else
        echo "Usage: patch <string>"
    fi
}



# Check for required dependencies
exists() {
    command -v "$1" > /dev/null 2>&1
}

abort() {
    yellow "--> Missing $1 ! installing..."
    apt install $1 -y
}

check() {
    for b in "$@"; do
        exists "$b" || abort "$b"
    done
}

# Check for a prop's existence
is_property_exists () {
    if [ $(grep -c "$1" "$2") -ne 0 ] ; then
        return 0
    else
        return 1
    fi
}

disable_avb_verify() {
    if [[ ! -d "$1" ]]; then
        warn "No such directory: $1"
        return
    fi
    fstab_files=$(find "$1" -type f -name "*fstab*")
    info "Disabling avb_verify in files: $fstab_files"
    if [[ -z "$fstab_files" ]]; then
        warn "No fstab files found in $1"
        return
    fi
    for fstab in $fstab_files; do
        if [[ -f $fstab ]]; then
            info "Processing $fstab"
            # Drop the whole avb / avb_keys / avb=<vbmeta_partition> token in one
            # go. Chaining partial patterns (",avb=vbmeta" then ",avb") leaves
            # the tail of longer flags behind - e.g. avb=vbmeta_system_ext turns
            # into a stray "_system_ext" flag - and fs_mgr then fails to parse
            # the entry, so first_stage_mount aborts and the device boot loops.
            # Both forms below require a neighbouring flag, so the fs_mgr field
            # can never be emptied out completely.
            sed -E -i \
                -e ':a' -e 's/,avb(_keys)?(=[^,[:space:]]*)?(,|[[:space:]]|$)/\3/' -e 'ta' \
                -e ':b' -e 's/([[:space:]])avb(_keys)?(=[^,[:space:]]*)?,/\1/' -e 'tb' \
                "$fstab"
        else
            warn "$fstab not found, please check it manually"
        fi
    done
}

remove_data_encrypt() {
    fstab_files=$(find "$1" -type f -name "*fstab*")
    info "Disabling data enc in files: $fstab_files"
    if [[ -z "$fstab_files" ]]; then
        yellow "No fstab files found in $1"
        return
    fi
    for fstab in $fstab_files; do
        if [[ -f $fstab ]]; then
            sed -i "s/,fileencryption=aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized+wrappedkey_v0//g" $fstab
            sed -i "s/,fileencryption=aes-256-xts:aes-256-cts:v2+emmc_optimized+wrappedkey_v0//g" $fstab
            sed -i "s/,fileencryption=aes-256-xts:aes-256-cts:v2//g" $fstab
            sed -i "s/,metadata_encryption=aes-256-xts:wrappedkey_v0//g" $fstab
            sed -i "s/,fileencryption=aes-256-xts:wrappedkey_v0//g" $fstab
            sed -i "s/,metadata_encryption=aes-256-xts//g" $fstab
            sed -i "s/,fileencryption=aes-256-xts//g" $fstab
            sed -i "s/fileencryption/encryptable/g" $fstab
            sed -i "s/,fileencryption=ice//g" $fstab
        else
            yellow "$fstab not found, please check it manually"
        fi
    done
}

# Resolve xiaomi.eu retail package names from extracted properties, regardless
# of whether the archive carried super.img, payload.bin, or new.dat.br.
rom_device_codename() {
    local images_dir="$1"
    local prop device
    for prop in vendor/build.prop vendor/etc/build.prop system/system/build.prop system/build.prop product/etc/build.prop odm/etc/build.prop; do
        [[ -f "$images_dir/$prop" ]] || continue
        device=$(grep -m1 -E '^ro\.product\.(vendor|system|product|odm)\.device=' "$images_dir/$prop" | cut -d '=' -f 2 | tr -d '\r')
        if [[ -n "$device" ]]; then
            printf '%s\n' "$device"
            return 0
        fi
    done
    return 1
}

extract_partition() {
    local part_img="$1"
    local part_name=$(basename "$part_img")
    local target_dir="$2"
    if [[ -f "$part_img" ]]; then
        if [[ $("${WORK_DIR}/bin/Linux/x86_64/gettype" -i "$part_img") == "ext" ]]; then
            pack_type="EXT"
            echo $pack_type > ${WORK_DIR}/bin/ddevice/fstype.txt
            sudo python3 "${WORK_DIR}/bin/imgextractor/imgextractor.py" "$part_img" "$target_dir" >/dev/null 2>&1 || { error "Extracting ${part_name} failed."; exit 1; }
            unpack "File ${part_name} extracted."
            rm -f "$part_img"
        elif [[ $("${WORK_DIR}/bin/Linux/x86_64/gettype" -i "$part_img") == "erofs" ]]; then
            pack_type="EROFS"
            echo $pack_type > ${WORK_DIR}/bin/ddevice/fstype.txt
            extract.erofs -x -i "$part_img" -o "$target_dir" > /dev/null 2>&1 || { error "Extracting ${part_name} failed." ; exit 1; }
            unpack "File ${part_name} extracted."
            rm -f "$part_img"
        else
            error "Unable to handle img, exit."
            exit 1
        fi
    else
        error "Missing partition image: ${part_img}"
        return 1
    fi
}

validate_rom_tree() {
    local images="$1"
    system_build_prop "$images" >/dev/null || return 1
    if [[ ! -s "$images/vendor/build.prop" && ! -s "$images/vendor/etc/build.prop" ]]; then
        error "Incomplete ROM extraction: missing vendor build.prop; refusing to continue build"
        return 1
    fi
}

system_build_prop() {
    local images="$1" prop
    # SAR on Qualcomm, partition-root build.prop on some MediaTek EU images.
    for prop in system/system/build.prop system/build.prop; do
        if [[ -s "$images/$prop" ]]; then
            printf '%s\n' "$images/$prop"
            return 0
        fi
    done
    error "Incomplete ROM extraction: missing system build.prop; refusing to continue build" >&2
    return 1
}

setprop_rc() {
    local target_section="$1"    # e.g., "on boot"
    local insert_value="$2"      # e.g., "setprop com.exx.c true"
    local file="$3"              # e.g., "a.rc"

    if [[ ! -f "$file" ]]; then
        echo "Error: file '$file' not found"
        return 1
    fi

    local temp_file="${file}.tmp"
    local matched=0

    > "$temp_file"

    while IFS= read -r line; do
        echo "$line" >> "$temp_file"

        if [[ "$matched" -eq 0 && "$line" == "$target_section" ]]; then
            matched=1
            while IFS= read -r next_line; do
                if [[ "$next_line" =~ ^[[:space:]] ]]; then
                    echo "$next_line" >> "$temp_file"
                else
                    # Insert your new value and break
                    while IFS= read -r value_line; do
                        [[ -n "$value_line" ]] && echo "    $value_line" >> "$temp_file"
                    done <<< "$insert_value"
                    echo "$next_line" >> "$temp_file"
                    break
                fi
            done
        fi
    done < "$file"

    mv "$temp_file" "$file"
}

change_prop() {
    local key="$1"
    local new_value="$2"
    local base_dir="$work_dir/build/baserom/images"

    if [[ -z "$key" || -z "$new_value" ]]; then
        echo "[INFO] - Usage: change_prop <property_key> <new_value>" >&2
        return 1
    fi

    if [[ ! -d "$base_dir" ]]; then
        echo "[ERROR] -  Directory '$base_dir' not found!" >&2
        return 1
    fi

    new_value=$(echo "$new_value" | tr -d '\r\n')
    local escaped_value
    escaped_value=$(printf '%s\n' "$new_value" | sed 's/[\/&#]/\\&/g')

    local found_file=""
    while IFS= read -r -d '' file; do
        if grep -q -E "^$key=" "$file"; then
            sed -i -E "s#^($key)=.*#\1=$escaped_value#" "$file"
            echo "[SYSTEM] - Updated '$key'"
            return 0
        fi
    done < <(find "$base_dir" -type f -name "build.prop" -print0)

    # If key not found in any file, append to the first build.prop
    local first_file
    first_file=$(find "$base_dir" -type f -name "build.prop" | head -n1)

    if [[ -n "$first_file" ]]; then
        echo "$key=$new_value" >> "$first_file"
        echo "[INFO] - Appended '$key=$new_value' to $first_file"
        return 0
    else
        echo "[INFO] - No build.prop files found to update or append." >&2
        return 1
    fi
}


mvsml() {
    local file_name="$1"
    local target_folder="$2"
    local framework_dir="$3"

    file_path=$(find "$framework_dir" -type f -name "$file_name")

    if [ -z "$file_path" ]; then
        echo "File $file_name not found in any dex folder within $framework_dir."
        return 1
    fi

    parent_dex_folder=$(dirname "$file_path" | sed "s|$framework_dir/||" | cut -d/ -f1)
    relative_path=$(echo "$file_path" | sed "s|$framework_dir/$parent_dex_folder/||")

    target_path="$target_folder/$relative_path"

    mkdir -p "$(dirname "$target_path")"

    mv "$file_path" "$target_path"

    echo "Moved $file_name to $target_path"
}

mvdir() {
    local folder_name="$1"
    local target_folder="$2"
    local framework_dir="$3"

    folder_path=$(find "$framework_dir" -type d -name "$folder_name")

    if [ -z "$folder_path" ]; then
        echo "Folder $folder_name not found in any dex folder within $framework_dir."
        return 1
    fi

    find "$folder_path" -type f -name "*.smali" | while read -r file_path; do
        parent_dex_folder=$(dirname "$file_path" | sed "s|$framework_dir/||" | cut -d/ -f1)
        relative_path=$(echo "$file_path" | sed "s|$framework_dir/$parent_dex_folder/||")

        target_path="$target_folder/$relative_path"

        mkdir -p "$(dirname "$target_path")"

        mv "$file_path" "$target_path"
    done

    echo "Moved all .smali files from $folder_name to $target_folder"
}

patch_file_context() {
    local partition="$1"
    local file_path="$2"
    local context="$3"
    local images_dir="$WORK_DIR/build/baserom/images"
    local config_dir="$images_dir/config"
    
    local config_fc="$config_dir/${partition}_file_contexts"
    if [ -f "$config_fc" ]; then
        if ! grep -q "$file_path" "$config_fc"; then
            echo "$file_path $context" >> "$config_fc"
        fi
    fi

    local image_fc="$images_dir/$partition/etc/selinux/${partition}_file_contexts"
    if [ -f "$image_fc" ]; then
        if ! grep -q "$file_path" "$image_fc"; then
            echo "$file_path $context" >> "$image_fc"
        fi
    fi
}

patch_sepolicy() {
    local partition="$1"
    local rule="$2"
    local images_dir="$WORK_DIR/build/baserom/images"

    local cil_file="$images_dir/$partition/etc/selinux/${partition}_sepolicy.cil"
    if [ -f "$cil_file" ]; then
        if ! grep -q -F "$rule" "$cil_file"; then
            echo "$rule" >> "$cil_file"
        fi
    fi
}

# ---------------------------------------------------------------------------
# ROM port helpers
# ---------------------------------------------------------------------------

# Resolve the file name a download link will land on. Xiaomi's own CDN appends
# a "?t=..." token, while SourceForge hides the real name behind a trailing
# "/download" and redirects to a mirror that adds "?viasf=1".
url_filename() {
    local url="${1%%\?*}"
    url="${url%%#*}"
    url="${url%/}"
    local name=$(basename "$url")
    if [ "$name" = "download" ]; then
        url="${url%/download}"
        name=$(basename "$url")
    fi
    echo "$name"
}

# Download a ROM (URL) or accept a local file; prints the resolved local path.
download_rom_file() {
    local rom="$1" kind="${2:-ROM}" target name
    if [ -f "$rom" ]; then
        printf '%s\n' "$rom"
        return 0
    fi
    if [[ "$rom" != *"http"* ]]; then
        error "$kind: Invalid parameter: $rom"
        return 1
    fi
    info "$kind: download link detected, starting download..."
    target=$(url_filename "$rom")
    aria2c --max-download-limit=1024M --file-allocation=none -s10 -x10 -j10 \
           --max-tries=5 --retry-wait=10 --continue=true --allow-overwrite=true \
           --auto-file-renaming=false \
           --user-agent="Mozilla/5.0" --referer="https://sourceforge.net/" \
           -o "${target}" "${rom}"
    if [ -f "${work_dir:-$WORK_DIR}/${target}" ]; then
        printf '%s\n' "${work_dir:-$WORK_DIR}/${target}"
        return 0
    fi
    # aria2c may have kept a Content-Disposition name of its own.
    name=$(ls -t "${work_dir:-$WORK_DIR}"/*.zip "${work_dir:-$WORK_DIR}"/*.tgz "${work_dir:-$WORK_DIR}"/*.tar.gz 2>/dev/null | head -n1)
    if [ -n "$name" ] && [ -f "$name" ]; then
        printf '%s\n' "$name"
        return 0
    fi
    error "$kind: Download error!"
    return 1
}

# Decompile an APK with apke.jar, patch one smali file, recompile and replace
# the APK in place.
# usage: patch_smali <apk_name> <smali_basename> <search> <replace> [regex]
# Escapes \n and \t inside <replace> are turned into real characters.
patch_smali() {
    local apk_name="$1" smali_name="$2" search="$3" replace="$4" mode="${5:-plain}"
    local apk_path target_dir filename smali_file out_dir patched
    apk_path=$(find "${work_dir:-$WORK_DIR}/build/portrom/images" -type f -name "$apk_name" 2>/dev/null | head -n1)
    if [[ -z "$apk_path" || ! -f "$apk_path" ]]; then
        warn "patch_smali: $apk_name not found, skipping"
        return 0
    fi
    mkdir -p "${work_dir:-$WORK_DIR}/tmp/smali"
    target_dir=$(dirname "$apk_path")
    filename=$(basename "$apk_path")
    out_dir="${work_dir:-$WORK_DIR}/tmp/smali/${apk_name}.out"
    rm -rf "$out_dir"
    java -jar "${work_dir:-$WORK_DIR}/bin/apktool/apke.jar" d -t raw -f -no-dex-debug -i "$apk_path" -o "$out_dir" >/dev/null 2>&1 \
        || { error "patch_smali: decompile $apk_name failed"; return 1; }
    smali_file=$(find "$out_dir" -type f -name "$smali_name" | head -n1)
    if [[ -z "$smali_file" ]]; then
        warn "patch_smali: $smali_name not found in $apk_name, skipping"
        rm -rf "$out_dir"
        return 0
    fi
    if [[ "$mode" == "regex" ]]; then
        python3 "${work_dir:-$WORK_DIR}/bin/smali_patch.py" "$smali_file" --search "$search" --replace "$replace" --regex || true
    else
        python3 "${work_dir:-$WORK_DIR}/bin/smali_patch.py" "$smali_file" --search "$search" --replace "$replace" || true
    fi
    patched="${work_dir:-$WORK_DIR}/tmp/smali/$filename"
    java -jar "${work_dir:-$WORK_DIR}/bin/apktool/apke.jar" b -f -i "$out_dir" -o "$patched" >/dev/null 2>&1 \
        || { error "patch_smali: recompile $apk_name failed"; return 1; }
    if [[ -f "$patched" ]]; then
        rm -rf "$target_dir/oat"
        cp -f "$patched" "$apk_path"
        patch "patch_smali: $apk_name / $smali_name patched"
    fi
    rm -rf "$out_dir" "$patched"
}

# Enable (or set the value of) a bool/integer feature in the device_features xml.
# usage: unlock_device_feature <description> <bool|integer> <feature_name> [value]
unlock_device_feature() {
    local desc="$1" type="$2" name="$3" value="${4:-true}"
    local feature_file
    feature_file=$(find "${work_dir:-$WORK_DIR}/build/portrom/images/product/etc/device_features" -name "${base_rom_code}.xml" 2>/dev/null | head -n1)
    [[ -f "$feature_file" ]] || feature_file=$(find "${work_dir:-$WORK_DIR}/build/portrom/images/product/etc/device_features" -name "*.xml" 2>/dev/null | head -n1)
    [[ -f "$feature_file" ]] || { warn "device_features xml not found, skipping [$name]"; return 0; }
    if grep -q "<${type} name=\"$name\"" "$feature_file"; then
        xmlstarlet ed -L -u "//${type}[@name='$name']" -v "$value" "$feature_file" 2>/dev/null \
            && patch "Feature [$name] = $value"
    else
        xmlstarlet ed -L -s "//features" -t elem -n "$type" -v "$value" "$feature_file" 2>/dev/null \
            && xmlstarlet ed -L -a "//${type}[last()]" -t attr -n "name" -v "$name" "$feature_file" 2>/dev/null \
            && patch "Feature [$name] = $value (added)"
    fi
}

# Set the ro.millet.netlink property, creating it when missing.
update_netlink() {
    local version="$1" file="$2"
    if is_property_exists ro.millet.netlink "$file"; then
        sed -i "s/ro.millet.netlink=.*/ro.millet.netlink=${version}/" "$file"
    else
        echo "ro.millet.netlink=${version}" >> "$file"
    fi
}
