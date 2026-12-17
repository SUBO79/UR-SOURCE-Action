# Tasks: UR-SOURCE-Action (Pure Stock Baseline)

- [x] T1: Remove all patch/mod directories and legacy `nothingsvn` repack scripts
- [x] T2: Copy `UR-SOURCE` `src/core/`, `bin/Linux/x86_64/`, `bin/vbmeta/`, `bin/flash/`, `bin/context_rules.json` and patch `src/core/utils.py` `prog_path`
- [x] T3: Implement headless `scripts/ur_pipeline.py` (7-stage pure UR-SOURCE pipeline)
- [x] T4: Rewrite `config.env`, `build.sh`, `uploadROM.sh`, `.github/workflows/build.yml`, `.gitignore`, `README.md`, and `.specify/` docs
- [x] T5: Write `tests/test_ur_pipeline.py`, update `tests/test_shell_scripts.py`, normalize LF line endings, and verify full test suite passes
- [x] T6: Add Stage 4.5 UR-SOURCE framework mods (`src/core/framework_mods.py` + `bin/{apktool,dfs,notification,wukong_toolbox}`) with Linux path fixes, OpenJDK 17 in CI, and end-to-end JAR cycle unit test
- [x] T7: Add Stage 4.6 UR-SOURCE APK mods (`src/core/apk_mods.py` for MiuiSystemUI, Settings, PowerKeeper, Provision + `bin/{apktool/APKEditor.jar,redivision,maxfps,themal,logo,settings_hero,settings_account_banner}`) with per-APK CI toggles and unit tests
- [x] T8: Add Stage 4.7 UR-SOURCE system mods (`src/core/system_mods.py` + `gh release download assets-v1` in `build.yml` + static `bin/{debloat,Move data-app to priv-app,prop,q_fix}`) and end-to-end unit tests
- [x] T9: Add Joyose.apk `max_fps` mod (Cách 1 — `ForceMaxFps` guard on `MiDFUtils` `/data/system/mcd/df`, `GameDFIMonitor` `/data/system/mcd/dfi`, `MtkTargetFps` `fstb_fps_list`, and `DisplayRefreshRateUtil` `OVERRIDE_GAME_FRESHRATE`) with A15 & A16 `smali.jar` DEX tests
- [x] T10: Add cloud batch-build workflow (`.github/workflows/build-all.yml`, `workflow_call` on `build.yml`, `device.txt`, `scripts/resolve_devices.py`, state tracking via release `build-state`, and unit tests)
- [x] T11: Add DEX 64K overflow (`Unsigned short value out of range`) recovery in `framework_mods.py` using `bin/redivision/redivision.jar` + clean framework mod retry and unit tests
- [x] T12: Add granular `mod_overrides` input in `build.yml` (`workflow_dispatch` + `workflow_call`) and allowlisted `scripts/apply_mod_overrides.py` + unit tests for Framework, APK, and System per-mod overrides
- [x] T13: Fix Android 17 (API 37) Google Photos / app spoofing in `wukong_toolbox` by stripping `final` from spoofed `android/os/Build` & `Build$VERSION` fields (`framework_mods.py`) and adding `PIXEL_2026_*` disable features in `UrPackageManagerHook.smali` + real `smali.jar` DEX tests
- [x] T14: Fix Android 17 APK mods in `apk_mods.py` — detect helper-delegated `MiDFUtils` `/data/system/mcd/df` writers in Joyose A17 (`w.smali`) and support `KeyguardTimeoutDropDownPreference.smali` (register-agnostic `oled -> lcd`) in Settings A17 + real `smali.jar` DEX tests
- [x] T15: Package and upload `App_OS4_17.zip` (`bin/App/OS4_17`) to GitHub Release `assets-v1` and wire `OS4` asset download in `build.yml`
- [x] T16: Fix `AccessibilityManagerService.addClient()` ART `VerifyError` on Android 15 (and A16/A17) by routing `return-wide` via `goto/16 :ur_a11y_ret_vX` trampoline placed outside `.catchall` / `monitor-exit` in `_patch_accessibility_manager_service_wukong_a15()` + real `smali.jar` tests on `K60_OS3_A15` and `frameworkA17`
- [x] T17: Package and upload `App_OS1_14.zip` (`bin/App/OS1_14`) to GitHub Release `assets-v1` and wire `OS1` asset download in `build.yml`
- [x] T18: Add Android 14 (OS1) compatibility patches — KeyStoreSecurityLevel/KeyStore2 A14 lambda anchor fallback in `framework_mods.py` (`wukong_toolbox`), OS1 `NotificationUtil`/`NotificationSettingsManager` + `shouldSuppressFold` fallback in `apk_mods.py`, `PowerKeeperApplication` (`a:Context` + `Lmiuix/app/Application;`) support in `thermal_manager`, and in-place `@id/miui_logo_view` patching in `_handle_replace_logo_hyperur` (`miui_version_card.xml`) so OS1 `Settings.apk` avoids missing `@style/MyCardView.Border` + unit tests
