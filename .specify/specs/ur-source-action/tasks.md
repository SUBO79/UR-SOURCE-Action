# Tasks: UR-SOURCE-Action (Pure Stock Baseline)

- [x] T1: Remove all patch/mod directories and legacy `nothingsvn` repack scripts
- [x] T2: Copy `UR-SOURCE` `src/core/`, `bin/Linux/x86_64/`, `bin/vbmeta/`, `bin/flash/`, `bin/context_rules.json` and patch `src/core/utils.py` `prog_path`
- [x] T3: Implement headless `scripts/ur_pipeline.py` (7-stage pure UR-SOURCE pipeline)
- [x] T4: Rewrite `config.env`, `build.sh`, `uploadROM.sh`, `.github/workflows/build.yml`, `.gitignore`, `README.md`, and `.specify/` docs
- [x] T5: Write `tests/test_ur_pipeline.py`, update `tests/test_shell_scripts.py`, normalize LF line endings, and verify full test suite passes
