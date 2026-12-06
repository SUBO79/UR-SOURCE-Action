# Tasks: UR-SOURCE-Action (Pure Stock Baseline)

- [x] T1: Remove all patch/mod directories and legacy `nothingsvn` repack scripts
- [x] T2: Copy `UR-SOURCE` `src/core/`, `bin/Linux/x86_64/`, `bin/vbmeta/`, `bin/flash/`, `bin/context_rules.json` and patch `src/core/utils.py` `prog_path`
- [x] T3: Implement headless `scripts/ur_pipeline.py` (7-stage pure UR-SOURCE pipeline)
- [x] T4: Rewrite `config.env`, `build.sh`, `uploadROM.sh`, `.github/workflows/build.yml`, `.gitignore`, `README.md`, and `.specify/` docs
- [x] T5: Write `tests/test_ur_pipeline.py`, update `tests/test_shell_scripts.py`, normalize LF line endings, and verify full test suite passes
- [x] T6: Add Stage 4.5 UR-SOURCE framework mods (`src/core/framework_mods.py` + `bin/{apktool,dfs,notification,wukong_toolbox}`) with Linux path fixes, OpenJDK 17 in CI, and end-to-end JAR cycle unit test
- [x] T7: Add Stage 4.6 UR-SOURCE APK mods (`src/core/apk_mods.py` for MiuiSystemUI, Settings, PowerKeeper, Provision + `bin/{apktool/APKEditor.jar,redivision,maxfps,themal,logo,settings_hero,settings_account_banner}`) with per-APK CI toggles and unit tests
- [x] T8: Add Stage 4.7 UR-SOURCE system mods (`src/core/system_mods.py` + `gh release download assets-v1` in `build.yml` + static `bin/{debloat,Move data-app to priv-app,prop,q_fix}`) and end-to-end unit tests
