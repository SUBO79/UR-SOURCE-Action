# Technical Plan: UR-SOURCE-Action

## Architecture
- `ur_mods/engine.py`: Headless extraction of `UR-SOURCE/src/tkui/tool.py` lines `7088..18892` and `20960..21130` with a pure-Python headless header (`_HeadlessLang`, `_HeadlessWin`, `_HeadlessProjectManager`, `_HeadlessSettings`, `configure_runtime`), zero `tkinter` or Windows-only imports.
- `scripts/prepare_assets.py`:
  - `--hydrate-app`: hardlinks (or copies) deduplicated files from `bin/App/_store` into `bin/App/{OS2_15,OS3_15,OS3_16}` per `bin/App/manifest.json`.
  - `--fetch-gms`: downloads external large GMS APKs per `bin/external_gms.json` (`GMS_ASSETS_BASE_URL` override supported).
  - `--cleanup-app`: removes materialized `bin/App/OS*` trees.
- `scripts/run_ur_mods.py`:
  - Maps `INSTALL_MODS`, `INSTALL_TOOLBOX`, `INSTALL_GMS`, `INSTALL_FONTS`, `CUSTOM_SETTINGS` and ROM region (`China` vs non-`China` GMS safety gate) onto `settings`.
  - Runs the full UR-SOURCE mod sequence (`_write_ur_info_rom`, Framework JARs, SystemUI, Settings, PowerKeeper, Provision, Debloat/Move/GMS/Lang/QFix/AddApk/Media/FontsMod/1Hz/RealFPS/AdvancedTexture/NFC/SecurityTheme/MEMC/Prop/DecryptRom).
  - Removes temporary staging files/folders from `build/baserom/images` before `packROM.sh`.
- Shell Pipeline:
  - `build.sh`, `packROM.sh`, `uploadROM.sh`, `functions.sh`, `bin/ddevice/{getROM,fetchINFO,genInstall}.sh`, `bin/package/DISABLE_AVB/DISABLEavb.sh`, `notify.py`, `upload_rom_api.py`.
- Workflow:
  - `.github/workflows/build.yml` (`workflow_dispatch` with `input_url`, `builder_name`, `builder_id`, `install_mods`, `install_toolbox`, `install_gms`, `install_fonts`, `upload_gdrive`, `custom_settings`).
