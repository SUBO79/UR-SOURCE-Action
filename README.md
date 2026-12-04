# UR-SOURCE-Action

Repo build ROM Xiaomi / HyperOS / Xiaomi.eu chạy tự động trên **GitHub Actions** bằng cách kết hợp:
- **Download, Unpack, DISABLE_AVB, Repack (`EXT`/`EROFS` + `lpmake super.img`) & Upload** từ `nothingsvn_xiaomi-toolbuild` (chỉ build ROM thường, không dùng chế độ Port ROM).
- **Toàn bộ mod Framework, MiuiSystemUI, Settings, PowerKeeper, Provision, App Mod, Fonts Mod, GMS, Media, Debloat, Prop** chạy headless từ `UR-SOURCE` (`ur_mods/engine.py`).

## Cấu trúc chính
- `.github/workflows/build.yml`: Workflow `HyperUR Xiaomi ROM Build` (`workflow_dispatch`).
- `build.sh`: Tải ROM (`payload.bin`, `*.new.dat.br`, `xiaomi.eu` `super.img*`), giải nén phân vùng, chuẩn bị assets, chạy `scripts/run_ur_mods.py` và vá `DISABLE_AVB`.
- `packROM.sh`: Đóng gói phân vùng (`make_ext4fs` / `mkfs.erofs`) và tạo `super.img`.
- `uploadROM.sh`: Tạo gói `.zip` (`HyperUR_<Version>_<Device>_<RomCode>_<Hash>_<Status>_<Date>_<BuildType>.zip`), tự động upload Google Drive nếu đủ secret hoặc bỏ qua an toàn nếu thiếu secret.
- `ur_mods/engine.py`: Bộ xử lý mod trích xuất thuần Python/Java từ `UR-SOURCE`, không phụ thuộc Tkinter/Windows.
- `scripts/prepare_assets.py`: Giải nén/hardlink `bin/App/_store` theo `bin/App/manifest.json` và tải APK GMS >90MB (`Velvet.apk`, `Gmail.apk`, `Phonesky.apk`) theo `bin/external_gms.json`.
- `scripts/run_ur_mods.py`: Điều phối chạy các mod theo `bin/setting.ini` + input workflow.

## Tham số khi chạy Actions (`workflow_dispatch`)
| Input | Mặc định | Mô tả |
| :--- | :--- | :--- |
| `input_url` | *(bắt buộc)* | Link tải ROM gốc / Xiaomi.eu ZIP |
| `builder_name` | `Usagi` | Tên người build ghi vào `.install` và thông báo |
| `builder_id` | `""` | Telegram User ID để nhận tin nhắn riêng khi xong/lỗi |
| `install_mods` | `true` | Bật/tắt toàn bộ mod của UR-SOURCE |
| `install_toolbox` | `true` | Bật/tắt Wukong Toolbox / FrameworkPatch |
| `install_gms` | `true` | Bật/tắt cài GMS (tự bỏ qua nếu ROM không phải China) |
| `install_fonts` | `true` | Bật/tắt Fonts Mod từ `bin/fonts` |
| `upload_gdrive` | `true` | Upload file ZIP lên Google Drive (nếu có secret) |
| `custom_settings` | `""` | Ghi đè key trong `bin/setting.ini`, ví dụ `fonts_mod=0,clock_seconds=1` |

## Secrets (tùy chọn — thiếu vẫn build ra `.zip` bình thường)
- **Telegram**: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHANNEL_ID`
- **Google Drive**: `GDRIVE_FOLDER_ID`, `GH_TOKEN`, `GH_REPO`, `RCLONE_TOKEN_PATH`
- **Nguồn tải APK GMS >90MB (tùy chọn)**: `GMS_ASSETS_BASE_URL` (mặc định dùng Release URL trong `bin/external_gms.json`)
