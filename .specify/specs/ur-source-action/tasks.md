# Tasks: UR-SOURCE-Action

- [x] Initialize `UR-SOURCE-Action` and `.specify/` workspace
- [x] Copy unpack/repack/AVB/upload infrastructure from `nothingsvn_xiaomi-toolbuild`
- [x] Copy UR-SOURCE mod assets, deduplicate `bin/App/`, and exclude >90MB GMS APKs via `bin/external_gms.json`
- [x] Generate headless `ur_mods/engine.py`, `scripts/prepare_assets.py`, and `scripts/run_ur_mods.py`
- [x] Write `build.sh`, `packROM.sh`, `uploadROM.sh`, `config.env`, `notify.py`, `.github/workflows/build.yml`, `.gitignore`, `.gitattributes`, `README.md`
- [x] Write and run automated verification suite (`tests/test_ur_mods_headless.py`, `tests/test_shell_scripts.py`)
