# Specification: UR-SOURCE-Action (Pure Stock Baseline)

## Overview
Rewrite `UR-SOURCE-Action` as a clean, **zero-patch** GitHub Actions ROM unpack/repack baseline powered directly by **UR-SOURCE**'s native engine (`src/core/` + `bin/Linux/x86_64/` + `bin/vbmeta/` + `bin/flash/`) while keeping ROM downloading from `nothingsvn_xiaomi-toolbuild` (`bin/ddevice/getROM.sh`) and Google Drive upload (`uploadROM.sh` + `upload_rom_api.py`).

## Functional Requirements
1. **Zero Patches / Zero Mods**: Remove all ROM patches/mods (`ur_mods/`, `scripts/run_ur_mods.py`, `scripts/prepare_assets.py`, `bin/App`, `bin/gms`, `bin/fonts`, `bin/media`, `bin/overlay_language`, `bin/wukong_toolbox`, `bin/debloat`, `bin/dfs`, `bin/maxfps`, `bin/notification`, `bin/prop`, `bin/q_fix`, `bin/themal`, `bin/apktool`, `bin/redivision`, etc.).
2. **ROM Download**: Keep `bin/ddevice/getROM.sh` + `functions.sh` (`aria2c`) to download Xiaomi official / SourceForge ROMs and extract device/version metadata.
3. **Headless UR-SOURCE Pipeline (`scripts/ur_pipeline.py`)**:
   - **Stage 1 (Extract)**: Extract `payload.bin` (or `super.img` / `*.new.dat.br`) into `build/rom/Source/`, optionally deleting source ZIP to conserve runner disk space.
   - **Stage 2 (Disable VBMeta + Firmware Images)**: Run `src/core/vbmeta_pack.py` (`avbtool.py --set_hashtree_disabled_flag`) on `vbmeta.img`, then move non-logical firmware `.img` files into `build/rom/images/`.
   - **Stage 3 (Unpack Logical Partitions)**: Unpack logical partitions (`erofs` via `extract.erofs`, `ext` via `imgextractor`, `f2fs` via `imgkit`) and persist `Source/config/parts_info`.
   - **Stage 4 (`HyperUR_firmware.txt`)**: Read `build.prop` files (first-write-wins) and generate `build/rom/HyperUR_firmware.txt` with `Codename=`, `Device name=`, `MI version=`, `Android release=`.
   - **Stage 4.5 (Framework Mods — `src/core/framework_mods.py`, toggleable via `config.env`)**: Stage and decompile `framework.jar`, `services.jar`, `miui-framework.jar`, `miui-services.jar` (`baksmali.jar`), apply enabled UR-SOURCE framework patches (`disable_signature_verification`, `disable_flag_secure`, `fix_theme_reset`, `fix_notification`, `enable_floating_window_all_app`, `increase_number_of_floating_windows`, `wukong_toolbox`, `enhanced_keyboard`, `dark_app_mode`, `enable_cts`, `disable_thermal_brightness`, `allow_apk_downgrade`), ensure `ro.control_privapp_permissions` / `ro.product.ur_device` build.prop keys, reassemble (`smali.jar` + `jar cfM`, fail-fast), and restore JARs into `Source/system/` & `Source/system_ext/`.
   - **Stage 4.6 (APK Mods — `src/core/apk_mods.py`, toggleable per-APK via `config.env`)**: Decompile, patch, recompile, and restore `MiuiSystemUI.apk` (`fix_earlier_notification`, `clock_color_style`, `clock_seconds`, `fix_notification_systemui`, `max_fps`), `Settings.apk` (`replace_logo_hyperur`, `screen_never_timeout`, `google_show_up`, `device_spes_info`, `my_device_hero_bg`, `my_account_banner`), `PowerKeeper.apk` (`max_fps`, `thermal_manager`, `fix_notification_powerkeeper`), and `Provision.apk` (`google_services_default`) via `APKEditor.jar` (and `redivision.jar` on OS3 A15 SystemUI), with fail-fast checks and staging cleanup.
   - **Stage 5 (Repack Logical Partitions)**: Patch `fs_config` (`fspatch`) and `file_contexts` (`contextpatch` + `bin/context_rules.json`), repack with `mkfs.erofs` / `make_ext4fs` / `mkfs.f2fs` + `sload.f2fs`, log per-partition status and print a `Partition Pack Summary` (succeeded/failed counts & names; fail fast if any partition fails).
   - **Stage 6 (Repack `super.img`)**: Read super group/size from `payload.bin` via `src/core/getsuper.py`, apply `DEVICE_SUPER_SIZE_OVERRIDES` (`houji`, `shennong`, `goku`), run `lpmake` Virtual-AB `--sparse`, clean individual `.img` files, and rename `Output/` to `HyperUR/`.
   - **Stage 7 (Stage Flashable Folder)**: Delete `images/recovery.img`, copy `bin/flash/*` (`META-INF/`, `UR_Flashing_Tool_Windows.bat`) into `build/rom/`, delete `Source/`.
4. **Package & Upload (`uploadROM.sh`)**: ZIP `build/rom/*` into `out/HyperUR_<Version>_<device_code>_<base_rom_code>_<hash>_<status>_<date>_PureStock.zip` and upload to Google Drive folder `1IqrHxFh2b9WIVmUz2bMjHw_lfS0xBIlI` under `<device_code>/`.
5. **GitHub Actions (`.github/workflows/build.yml`)**: Ubuntu 26.04 (`ubuntu-latest`) compatible — no `/etc/apt/sources.list.d` deletion, no `sudo -E`, no JDK, `sudo pip3 install --break-system-packages --ignore-installed`.

## Acceptance Criteria
- `src/core/*` and `scripts/ur_pipeline.py` import cleanly headless (no `tkinter`).
- No leftover patch directories or files >= 99 MB exist in the repository.
- All shell scripts use LF line endings and pass `bash -n`.
- All Python files pass `py_compile` and unit tests (`python -m unittest discover -s tests -v`).
