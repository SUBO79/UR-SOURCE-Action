# UR-SOURCE-Action

GitHub Actions pipeline for unpacking, applying **UR-SOURCE framework mods**, and repacking Xiaomi HyperOS / MIUI ROMs using **UR-SOURCE's native engine**.

## Pipeline Flow
1. **Download ROM** (`bin/ddevice/getROM.sh` from `nothingsvn_xiaomi-toolbuild` via `aria2c`).
2. **Extract `payload.bin`** (or `super.img` / `*.new.dat.br`) into `build/rom/Source/`, caching super metadata and removing `payload.bin` to conserve disk space.
3. **Disable VBMeta** (`src/core/vbmeta_pack.py` + `bin/vbmeta/avbtool.py --set_hashtree_disabled_flag`) and move firmware images into `build/rom/images/`.
4. **Unpack logical partitions** (`extract.erofs`, `imgextractor`, `imgkit`) and write `build/rom/HyperUR_firmware.txt`.
5. **Stage 4.5 — Framework Mods** (`src/core/framework_mods.py`, toggleable via `config.env` / workflow inputs):
   - Stages and decompiles `framework.jar`, `services.jar`, `miui-framework.jar`, `miui-services.jar` (`baksmali.jar`), applies enabled UR-SOURCE framework patches (`disable_signature_verification`, `disable_flag_secure`, `fix_theme_reset`, `fix_notification`, `enable_floating_window_all_app`, `increase_number_of_floating_windows`, `wukong_toolbox`, `enhanced_keyboard`, `dark_app_mode`, `enable_cts`, `disable_thermal_brightness`, `allow_apk_downgrade`), reassembles (`smali.jar` + `jar cfM`), and restores back into `Source/system/` and `Source/system_ext/`.
6. **Stage 4.6 — APK Mods** (`src/core/apk_mods.py`, toggleable per-APK via `config.env` / workflow inputs):
   - Uses `APKEditor.jar` (and `redivision.jar` for OS3 A15 SystemUI) to decompile, patch, recompile, and restore `MiuiSystemUI.apk`, `Settings.apk`, `PowerKeeper.apk`, and `Provision.apk`.
7. **Stage 4.7 — System / Partition Mods** (`src/core/system_mods.py`, heavy assets fetched on demand via `gh release download assets-v1`):
   - Runs all 15 UR-SOURCE post-APK mods (`auto_debloat`, `auto_move_data_app`, `auto_copy_gms`, `auto_copy_lang`, `auto_copy_q_fix`, `auto_add_apk`, `auto_copy_media`, `fonts_mod`, `set_1hz`, `real_fps`, `fix_AdvancedTexture`, `fix_nfc`, `fix_security_theme`, `Unlock_MEMC_frc`, `auto_prop`) and reclaims Release asset disk space before repacking partitions.
8. **Repack logical partitions** (`fspatch` + `contextpatch` + `mkfs.erofs` / `make_ext4fs` / `mkfs.f2fs`) with a per-partition summary and eager cleanup of `Source/<part>/`.
9. **Repack `super.img`** (`getsuper` + `DEVICE_SUPER_SIZE_OVERRIDES` + `lpmake` Virtual-AB sparse -> `build/rom/HyperUR/super.img`).
10. **Stage flashable ROM** (remove `images/recovery.img`, copy `bin/flash/*`, remove `Source/`) and ZIP + upload to Google Drive (`1hxTHOs5ua7Q5uWs236hGW_6X7jxaifKq/<device_code>/<OS>/`).

## Running Locally / Tests
```bash
python -m unittest discover -s tests -v
```
