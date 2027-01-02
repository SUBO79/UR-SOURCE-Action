#!/usr/bin/env python3
"""Safely apply comma-separated ``key=true|false`` mod overrides to ``config.env``."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ALLOWED_MOD_KEYS: frozenset[str] = frozenset({
    # Stage 4.5: Framework mods
    "enable_framework_mods",
    "disable_signature_verification",
    "disable_flag_secure",
    "fix_theme_reset",
    "fix_notification",
    "enable_floating_window_all_app",
    "increase_number_of_floating_windows",
    "wukong_toolbox",
    "enhanced_keyboard",
    "dark_app_mode",
    "enable_cts",
    "disable_thermal_brightness",
    "allow_apk_downgrade",
    # Stage 4.6: APK mods
    "enable_apk_mods",
    "enable_systemui_mods",
    "enable_settings_mods",
    "enable_powerkeeper_mods",
    "enable_joyose_mods",
    "enable_provision_mods",
    "enable_contacts_mods",
    "enable_mms_mods",
    "enable_plugin_mods",
    "fix_earlier_notification",
    "clock_color_style",
    "clock_seconds",
    "fix_notification_systemui",
    "max_fps",
    "dual_signal",
    "cc_header_info",
    "replace_logo_hyperur",
    "screen_never_timeout",
    "google_show_up",
    "device_spes_info",
    "my_device_hero_bg",
    "my_account_banner",
    "settings_glass",
    "contacts_glass",
    "mms_glass",
    "plugin_slider_percent",
    "plugin_liquid_glass",
    "plugin_media_blur",
    "thermal_manager",
    "fix_notification_powerkeeper",
    "unlock_smart_fps",
    "disable_cloud_powerkeeper",
    "anti_kill_powerkeeper",
    "disable_telemetry_powerkeeper",
    "google_services_default",
    # Stage 4.7: System mods
    "enable_system_mods",
    "auto_debloat",
    "auto_move_data_app",
    "auto_copy_gms",
    "auto_copy_lang",
    "auto_copy_q_fix",
    "auto_add_apk",
    "auto_copy_media",
    "fonts_mod",
    "set_1hz",
    "real_fps",
    "fix_AdvancedTexture",
    "fix_nfc",
    "fix_security_theme",
    "Unlock_MEMC_frc",
    "auto_prop",
})


def parse_overrides(raw: str) -> tuple[dict[str, str], list[str]]:
    """Parse ``key=true|false`` pairs against ``ALLOWED_MOD_KEYS``.

    Returns ``(valid_overrides, ignored_tokens)``.
    """
    valid: dict[str, str] = {}
    ignored: list[str] = []
    if not raw or not raw.strip():
        return valid, ignored

    for token in re.split(r"[,;\s]+", raw.strip()):
        if not token:
            continue
        if "=" not in token:
            ignored.append(token)
            continue
        key, _, val_raw = token.partition("=")
        key = key.strip()
        val = val_raw.strip().lower()
        if key not in ALLOWED_MOD_KEYS or val not in ("true", "false"):
            ignored.append(token)
            continue
        valid[key] = val
    return valid, ignored


def apply_overrides_to_config(config_path: Path, raw_overrides: str) -> tuple[dict[str, str], list[str]]:
    """Update matching ``key=...`` lines in ``config_path`` (preserving LF endings)."""
    valid, ignored = parse_overrides(raw_overrides)
    if not valid:
        return {}, ignored

    lines = config_path.read_text(encoding="utf-8").splitlines()
    applied: dict[str, str] = {}
    out_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in line:
            key, _, _ = line.partition("=")
            key_clean = key.strip()
            if key_clean in valid:
                out_lines.append(f"{key_clean}={valid[key_clean]}")
                applied[key_clean] = valid[key_clean]
                continue
        out_lines.append(line)

    # Append any valid allowlisted key not yet present in config.env
    for key, val in valid.items():
        if key not in applied:
            out_lines.append(f"{key}={val}")
            applied[key] = val

    config_path.write_bytes(("\n".join(out_lines) + "\n").encode("utf-8"))
    return applied, ignored


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    cfg_path = Path(args[0]) if args else Path("config.env")
    raw = args[1] if len(args) > 1 else os.environ.get("MOD_OVERRIDES", "")

    if not cfg_path.is_file():
        print(f"[ERROR] Config file not found: {cfg_path}", file=sys.stderr)
        return 1

    applied, ignored = apply_overrides_to_config(cfg_path, raw)
    for bad in ignored:
        print(f"[WARN] Ignoring invalid mod override: {bad}")
    if applied:
        summary = ", ".join(f"{k}={v}" for k, v in applied.items())
        print(f"[INFO] Applied mod overrides ({len(applied)}): {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
