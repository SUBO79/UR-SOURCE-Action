#!/bin/bash
set -o pipefail

work_dir=$(pwd)
source "$work_dir/functions.sh"
tools_dir="$work_dir/bin/$(uname)/$(uname -m)"
export PATH="$tools_dir:$PATH"

super_list="vendor mi_ext odm odm_dlkm system system_dlkm vendor_dlkm product product_dlkm system_ext"
androidVER=$(cat "$work_dir/bin/ddevice/androidver.txt")
rom_os=$(cat "$work_dir/bin/ddevice/rom_os.txt")
device_code=$(cat "$work_dir/bin/ddevice/device_f.txt")
getvar=$(cat "$work_dir/bin/ddevice/device_f.txt")
PACK_TYPE=$(cat "$work_dir/bin/ddevice/fstype.txt")
baserom_type=$(cat "$work_dir/bin/ddevice/romtype.txt" 2>/dev/null || true)

if [[ "$baserom_type" == "eu" ]]; then
    super_list=$(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["partitions"]))' "$work_dir/build/baserom/archive-report.json") || {
        error "Missing Xiaomi.eu partition report; refusing incomplete repack"
        exit 1
    }
    [[ -n "$super_list" ]] || { error "Empty Xiaomi.eu logical partition list"; exit 1; }
fi

eu_super_size=$(cat "$work_dir/bin/ddevice/superSize.txt" 2>/dev/null | tr -d '[:space:]' || true)
if [[ ${baserom_type} == 'eu' && $eu_super_size =~ ^[0-9]+$ ]]; then
    superSize=$eu_super_size
    repack "Super image size from BASEROM [super.img]: ${superSize}"
else
    superSize=$(bash "$work_dir/bin/getSuperSize.sh" "$getvar")
    repack "Super image size: ${superSize}"
fi

repack "Packing super.img (${PACK_TYPE})"
for pname in ${super_list}; do
    if [[ -d "$work_dir/build/baserom/images/$pname" ]]; then
        thisSize=$(du -sb "$work_dir/build/baserom/images/${pname}" | awk '{print $1}')
        if [[ $androidVER == "12" ]]; then
            case $pname in
                odm) addSize=104217728 ;;
                system|vendor|system_ext|product) addSize=114217728 ;;
                *) addSize=8054432 ;;
            esac
        else
            case $pname in
                mi_ext|odm|system|vendor|system_ext|product) addSize=100000000 ;;
                *) addSize=8054432 ;;
            esac
        fi

        thisSize=$(echo "$thisSize + $addSize" | bc)
        if [[ "$PACK_TYPE" == "EXT" ]]; then
            python3 "$work_dir/bin/fix_selinux.py" \
                "$work_dir/build/baserom/images/${pname}" \
                "$work_dir/build/baserom/images/config/${pname}_fs_config" \
                "$work_dir/build/baserom/images/config/${pname}_file_contexts" >/dev/null 2>&1
            make_ext4fs -J -T "$(date +%s)" \
                -S "$work_dir/build/baserom/images/config/${pname}_file_contexts" \
                -l "$thisSize" \
                -C "$work_dir/build/baserom/images/config/${pname}_fs_config" \
                -L "${pname}" -a "${pname}" \
                "$work_dir/build/baserom/images/${pname}.img" \
                "$work_dir/build/baserom/images/${pname}" >/dev/null 2>&1 || {
                error "Packing ${pname}.img failed"
                exit 1
            }
        elif [[ "$PACK_TYPE" == "EROFS" ]]; then
            python3 "$work_dir/bin/fix_selinux.py" \
                "$work_dir/build/baserom/images/${pname}" \
                "$work_dir/build/baserom/images/config/${pname}_fs_config" \
                "$work_dir/build/baserom/images/config/${pname}_file_contexts" >/dev/null 2>&1
            mkfs.erofs --quiet -zlz4hc,9 --mount-point "${pname}" \
                --fs-config-file="$work_dir/build/baserom/images/config/${pname}_fs_config" \
                --file-contexts="$work_dir/build/baserom/images/config/${pname}_file_contexts" \
                "$work_dir/build/baserom/images/${pname}.img" \
                "$work_dir/build/baserom/images/${pname}" >/dev/null 2>&1 || {
                error "Packing ${pname}.img failed"
                exit 1
            }
        else
            error "Unable to handle img type [$PACK_TYPE], exit."
            exit 1
        fi

        if [[ -s "$work_dir/build/baserom/images/${pname}.img" ]]; then
            repack "Packing [${pname}.img] success"
        else
            error "Packing [${pname}.img] produced empty/missing file!"
            exit 1
        fi
    fi
done

if [[ "$baserom_type" == "eu" ]]; then
    for pname in $super_list; do
        [[ -s "$work_dir/build/baserom/images/${pname}.img" ]] || {
            error "Missing EU logical image after repack: ${pname}"
            exit 1
        }
    done
fi

vendor_prop="$work_dir/build/baserom/images/vendor/build.prop"
[[ -f "$vendor_prop" ]] || vendor_prop="$work_dir/build/baserom/images/vendor/etc/build.prop"
if grep -q "^ro.build.ab_update=true" "$vendor_prop"; then
    is_ab_device=true
else
    is_ab_device=false
fi

if [[ "$is_ab_device" == false ]]; then
    repack "Packing super.img for A-only device"
    GROUP_SIZE=$((superSize - 268435456))
    lpargs="-F --output $work_dir/build/baserom/images/super.img --metadata-size 65536 --super-name super --metadata-slots 2 --block-size 4096 --device super:$superSize --group=qti_dynamic_partitions:$GROUP_SIZE"

    for pname in ${super_list}; do
        if [[ -f "$work_dir/build/baserom/images/${pname}.img" ]]; then
            subsize=$(du -sb "$work_dir/build/baserom/images/${pname}.img" | awk '{print $1}')
            repack "Super sub-partition [$pname] size: [$subsize]"
            lpargs="$lpargs --partition ${pname}:readonly:${subsize}:qti_dynamic_partitions --image ${pname}=$work_dir/build/baserom/images/${pname}.img"
        fi
    done
else
    repack "Packing super.img for V-AB device"
    GROUP_SIZE=$((superSize - 268435456))
    lpargs="-F --sparse --virtual-ab --output $work_dir/build/baserom/images/super.img --metadata-size 65536 --super-name super --metadata-slots 3 --block-size 4096 --device super:$superSize --group=qti_dynamic_partitions_a:$GROUP_SIZE --group=qti_dynamic_partitions_b:$GROUP_SIZE"

    for pname in ${super_list}; do
        if [[ -f "$work_dir/build/baserom/images/${pname}.img" ]]; then
            subsize=$(du -sb "$work_dir/build/baserom/images/${pname}.img" | awk '{print $1}')
            repack "Super sub-partition [$pname] size: [$subsize]"
            lpargs="$lpargs --partition ${pname}_a:readonly:${subsize}:qti_dynamic_partitions_a --image ${pname}_a=$work_dir/build/baserom/images/${pname}.img --partition ${pname}_b:readonly:0:qti_dynamic_partitions_b"
        fi
    done
fi

if [[ "$lpargs" != *"--partition "* ]]; then
    error "No partitions to pack into super.img"
    exit 1
fi

lpmake $lpargs || { error "Packing super.img failed"; exit 1; }

if [[ -f "$work_dir/build/baserom/images/super.img" ]]; then
    repack "Successfully packed super.img."
else
    error "Unable to pack super.img."
    exit 1
fi

for pname in ${super_list}; do
    rm -rf "$work_dir/build/baserom/images/${pname}.img" 2>/dev/null || true
done

find "$work_dir/build" -exec touch -t 200901010000.00 {} + 2>/dev/null || true
