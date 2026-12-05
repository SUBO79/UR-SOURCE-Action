# Technical Plan: UR-SOURCE-Action (Pure Stock Baseline)

1. **Cleanup**: Remove `ur_mods/`, `scripts/run_ur_mods.py`, `scripts/prepare_assets.py`, `packROM.sh`, all `bin/` patch/mod folders, and `nothingsvn` repack helpers while preserving `bin/ddevice/getROM.sh`, `functions.sh`, `notify.py`, `upload_rom_api.py`, `Version`, and `.specify/`.
2. **Engine Import**: Copy `UR-SOURCE/src/core/*.py`, `UR-SOURCE/bin/Linux/x86_64/`, `UR-SOURCE/bin/vbmeta/` (excluding `magiskboot.exe` / `__pycache__`), `UR-SOURCE/bin/flash/`, and `UR-SOURCE/bin/context_rules.json`. Patch `prog_path` in `src/core/utils.py` to resolve relative to `__file__`.
3. **Headless Pipeline**: Implement `scripts/ur_pipeline.py` reproducing UR-SOURCE's 7 stages cleanly without `tkinter`.
4. **Orchestration & CI**: Update `config.env`, `build.sh`, `uploadROM.sh`, `.github/workflows/build.yml`, `.gitignore`, and `README.md`.
5. **Verification**: Replace mod tests with `tests/test_ur_pipeline.py` and updated `tests/test_shell_scripts.py`, normalize LF endings, and run full `unittest` suite.
