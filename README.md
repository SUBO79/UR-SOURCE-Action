# UR-SOURCE-Action (Pure Stock Baseline)

GitHub Actions pipeline for unpacking and repacking Xiaomi HyperOS / MIUI ROMs using **UR-SOURCE's native engine** with **zero patches/mods**.

## Pipeline Flow
1. **Download ROM** (`bin/ddevice/getROM.sh` from `nothingsvn_xiaomi-toolbuild` via `aria2c`).
2. **Extract `payload.bin`** (or `super.img` / `*.new.dat.br`) into `build/rom/Source/`.
3. **Disable VBMeta** (`src/core/vbmeta_pack.py` + `bin/vbmeta/avbtool.py --set_hashtree_disabled_flag`) and move firmware images into `build/rom/images/`.
4. **Unpack logical partitions** (`extract.erofs`, `imgextractor`, `imgkit`) and write `build/rom/HyperUR_firmware.txt`.
5. **Repack logical partitions** (zero patches; `fspatch` + `contextpatch` + `mkfs.erofs` / `make_ext4fs` / `mkfs.f2fs`) with a per-partition summary.
6. **Repack `super.img`** (`getsuper` + `DEVICE_SUPER_SIZE_OVERRIDES` + `lpmake` Virtual-AB sparse -> `build/rom/HyperUR/super.img`).
7. **Stage flashable ROM** (remove `images/recovery.img`, copy `bin/flash/*`, remove `Source/`) and ZIP + upload to Google Drive (`1IqrHxFh2b9WIVmUz2bMjHw_lfS0xBIlI/<device_code>/`).

## Running Locally / Tests
```bash
python -m unittest discover -s tests -v
```
