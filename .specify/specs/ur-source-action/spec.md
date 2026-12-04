# Specification: UR-SOURCE-Action

## Overview
`UR-SOURCE-Action` is a standalone, GitHub-Actions-ready Xiaomi/HyperOS ROM build pipeline combining:
- **Download, Unpack, AVB Patch, Repack & Upload** from `nothingsvn_xiaomi-toolbuild` (normal ROM build mode only: `payload.bin`, `*.new.dat.br`, `xiaomi.eu` sparse `super.img*`).
- **Headless Framework, SystemUI, Settings, PowerKeeper, Provision & System Mods** extracted from `UR-SOURCE` (`src/tkui/tool.py` + `bin/`).

## Requirements & Acceptance Criteria
1. **Standard Build Pipeline (`build.sh` -> `packROM.sh` -> `uploadROM.sh`)**
   - Supports URL/local ROM download via `bin/ddevice/getROM.sh`.
   - Unpacks `payload.bin`, `new.dat.br`, and `xiaomi.eu` `super.img*` into `build/baserom/images/`.
   - Validates ROM tree (`system` + `vendor` `build.prop`), resolves EU codenames, runs `fetchINFO.sh` + `genInstall.sh`.
   - Hydrates deduplicated `bin/App/` assets and fetches >90 MB GMS assets externally when `China` ROM & GMS enabled.
   - Runs `scripts/run_ur_mods.py` cleanly without GUI/Tkinter or Windows binaries.
   - Applies `bin/package/DISABLE_AVB/DISABLEavb.sh`, repacks `EXT`/`EROFS` + `super.img`, and packages flashable `.zip` (`HyperUR_<Version>_<Device>_<RomCode>_<Hash>_<Status>_<Date>_<BuildType>.zip`).
2. **Asset Deduplication & GitHub 100 MB Compliance**
   - Every git-tracked file in `UR-SOURCE-Action/` MUST be `< 99 MB` (no file >= 100 MB).
   - `bin/App/` deduplicates identical APKs/XMLs across `OS2_15`, `OS3_15`, `OS3_16` into `bin/App/_store/<sha256[:16]>_<filename>` with `bin/App/manifest.json`.
   - External GMS APKs >= 90 MB (`Velvet.apk`, `Gmail.apk`, `Phonesky.apk`) are described in `bin/external_gms.json` and fetched on demand.
3. **Optional Notifications & Cloud Upload**
   - `notify.py` gracefully no-ops with exit code 0 when `TELEGRAM_BOT_TOKEN` or `TELEGRAM_CHANNEL_ID` is absent.
   - `uploadROM.sh setup` & `uploadROM.sh` gracefully skip Google Drive upload when secrets/folder ID are absent while still creating the flashable ZIP in `out/`.
4. **Line Endings & CI Verification**
   - All `.sh` files use LF (`\n`), no CRLF (`\r\n`).
   - Headless import/execution of `ur_mods.engine`, `scripts/prepare_assets.py`, `scripts/run_ur_mods.py` works with `tkinter` unavailable.
