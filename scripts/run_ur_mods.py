#!/usr/bin/env python3
"""Headless runner for the UR-SOURCE mod pipeline on an unpacked ROM tree."""
from __future__ import annotations

import argparse
import os
import shutil
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from ur_mods import engine  # noqa: E402


FRAMEWORK_KEYS = (
    'fix_bootloop_a15',
    'disable_signature_verification',
    'disable_flag_secure',
    'fix_theme_reset',
    'fix_notification',
    'enable_floating_window_all_app',
    'increase_number_of_floating_windows',
    'wukong_toolbox',
    'enhanced_keyboard',
    'dark_app_mode',
    'enable_cts',
    'disable_thermal_brightness',
    'allow_apk_downgrade',
)
FRAMEWORK_HANDLERS = {
    'fix_bootloop_a15': '_handle_fix_bootloop_a15',
    'disable_signature_verification': '_handle_disable_signature_verification',
    'disable_flag_secure': '_handle_disable_flag_secure',
    'fix_theme_reset': '_handle_fix_theme_reset',
    'fix_notification': '_handle_fix_notification',
    'enable_floating_window_all_app': '_handle_enable_floating_window_all_app',
    'increase_number_of_floating_windows': '_handle_increase_number_of_floating_windows',
    'wukong_toolbox': '_handle_wukong_toolbox',
    'enhanced_keyboard': '_handle_enhanced_keyboard',
    'dark_app_mode': '_handle_dark_app_mode',
    'enable_cts': '_handle_enable_cts',
    'disable_thermal_brightness': '_handle_disable_thermal_brightness',
    'allow_apk_downgrade': '_handle_allow_apk_downgrade',
}

SYSTEMUI_KEYS = (
    'fix_earlier_notification',
    'clock_color_style',
    'clock_seconds',
    'fix_notification_systemui',
    'max_fps',
)
SYSTEMUI_HANDLERS = {
    'fix_earlier_notification': '_handle_fix_earlier_notification',
    'clock_color_style': '_handle_clock_color_style',
    'clock_seconds': '_handle_clock_seconds',
    'fix_notification_systemui': '_handle_fix_notification_systemui',
    'max_fps': '_handle_max_fps_systemui',
}

SETTINGS_KEYS = (
    'replace_logo_hyperur',
    'screen_never_timeout',
    'google_show_up',
    'device_spes_info',
    'my_device_hero_bg',
    'my_account_banner',
)
SETTINGS_HANDLERS = {
    'replace_logo_hyperur': '_handle_replace_logo_hyperur',
    'screen_never_timeout': '_handle_screen_never_timeout',
    'google_show_up': '_handle_google_show_up',
    'device_spes_info': '_handle_device_spes_info',
    'my_device_hero_bg': '_handle_my_device_hero_bg',
    'my_account_banner': '_handle_my_account_banner',
}

POWERKEEPER_KEYS = (
    'max_fps',
    'thermal_manager',
    'fix_notification_powerkeeper',
)
POWERKEEPER_HANDLERS = {
    'max_fps': '_handle_max_fps',
    'thermal_manager': '_handle_thermal_manager',
    'fix_notification_powerkeeper': '_handle_fix_notification_powerkeeper',
}

PROVISION_KEYS = ('google_services_default',)
PROVISION_HANDLERS = {
    'google_services_default': '_handle_google_services_default',
}

ALL_MOD_KEYS = set(
    FRAMEWORK_KEYS
    + SYSTEMUI_KEYS
    + SETTINGS_KEYS
    + POWERKEEPER_KEYS
    + PROVISION_KEYS
    + (
        'auto_debloat',
        'auto_move_data_app',
        'auto_copy_gms',
        'auto_copy_lang',
        'auto_copy_q_fix',
        'auto_add_apk',
        'auto_copy_media',
        'fonts_mod',
        'set_1hz',
        'real_fps',
        'fix_AdvancedTexture',
        'fix_nfc',
        'fix_security_theme',
        'Unlock_MEMC_frc',
        'auto_prop',
        'decrypt_rom',
    )
)


def _parse_bool(val: str | None, default: bool = True) -> bool:
    if val is None or val == '':
        return default
    return val.strip().lower() in ('1', 'true', 'yes', 'on')


def _parse_overrides(raw_csv: str, extra_pairs: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    items = []
    if raw_csv:
        items.extend(part.strip() for part in raw_csv.replace(';', ',').split(','))
    items.extend(extra_pairs or ())
    for item in items:
        if not item or '=' not in item:
            continue
        k, v = item.split('=', 1)
        out[k.strip()] = v.strip()
    return out


def _cleanup_staging_artifacts(rom_dir: str) -> None:
    """Remove temporary JARs, APKs, and decompiled staging trees inside rom_dir."""
    temp_dirs = (
        'Source',
        'framework_unpacked',
        'services_unpacked',
        'miui_framework_unpacked',
        'miui_services_unpacked',
        'MiuiSystemUI_apk_src',
        'Settings_apk_src',
        'PowerKeeper_apk_src',
        'Provision_apk_src',
    )
    temp_files = (
        'smali.jar',
        'baksmali.jar',
        'APKEditor.jar',
        'redivision.jar',
        'DexRedivision.txt',
        'framework.jar',
        'services.jar',
        'miui-framework.jar',
        'miui-services.jar',
        'MiuiSystemUI.apk',
        'MiuiSystemUI_redivision.apk',
        'Settings.apk',
        'PowerKeeper.apk',
        'Provision.apk',
    )
    for d in temp_dirs:
        p = os.path.join(rom_dir, d)
        if os.path.islink(p):
            os.unlink(p)
        elif os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
    for f in temp_files:
        p = os.path.join(rom_dir, f)
        if os.path.lexists(p):
            try:
                os.remove(p)
            except OSError:
                pass


def _run_handlers(keys, handler_map, work_path: str, label: str, results: list[tuple[str, str]]) -> bool:
    ok_all = True
    for key in keys:
        if getattr(engine.settings, key, '0') != '1':
            continue
        handler_name = handler_map.get(key)
        handler = getattr(engine, handler_name, None) if handler_name else None
        if handler is None:
            results.append((f'{label}:{key}', 'SKIPPED (no handler)'))
            continue
        try:
            handler(work_path, engine.settings)
            results.append((f'{label}:{key}', 'OK'))
        except Exception as exc:
            print(f'[{label}] Handler {handler_name} for {key} failed: {exc}')
            results.append((f'{label}:{key}', f'FAILED ({exc})'))
            ok_all = False
    return ok_all


def main() -> int:
    parser = argparse.ArgumentParser(description='Run headless UR-SOURCE mods on unpacked ROM')
    parser.add_argument('--rom-dir', required=True, help='Path to unpacked partition tree (e.g. build/baserom/images)')
    parser.add_argument('--repo-root', default=REPO_ROOT, help='Path to UR-SOURCE-Action root')
    parser.add_argument('--region', default=os.environ.get('DEVICE_TYPE', 'China'), help='ROM region (China, Global, EU, ...)')
    parser.add_argument('--setting-ini', default='', help='Optional custom setting.ini path')
    parser.add_argument('--override', action='append', default=[], help='Setting override key=val')
    parser.add_argument('--skip-all', action='store_true', help='Disable all mods and exit 0 cleanly')
    args = parser.parse_args()

    rom_dir = os.path.abspath(args.rom_dir)
    if not os.path.isdir(rom_dir):
        print(f'[run_ur_mods] ERROR: rom-dir does not exist: {rom_dir}')
        return 1

    custom_overrides = _parse_overrides(os.environ.get('CUSTOM_SETTINGS', ''), args.override)
    install_mods = _parse_bool(os.environ.get('INSTALL_MODS'), True)
    install_toolbox = _parse_bool(os.environ.get('INSTALL_TOOLBOX'), True)
    install_gms = _parse_bool(os.environ.get('INSTALL_GMS'), True)
    install_fonts = _parse_bool(os.environ.get('INSTALL_FONTS'), True)

    engine.configure_runtime(
        repo_root=args.repo_root,
        work_path=rom_dir,
        setting_ini=args.setting_ini or None,
    )

    if args.skip_all or (not install_mods and not install_toolbox):
        print('[run_ur_mods] All mods skipped (install_mods=false & install_toolbox=false).')
        return 0

    if not install_mods:
        # Mirror nothingsvn semantics when install_mods=false & install_toolbox=true
        for key in ALL_MOD_KEYS:
            engine.settings.set_value(key, '0')
        if install_toolbox:
            engine.settings.set_value('wukong_toolbox', '1')
            engine.settings.set_value('real_fps', '1')
    else:
        if not install_toolbox:
            engine.settings.set_value('wukong_toolbox', '0')
        if not install_gms:
            engine.settings.set_value('auto_copy_gms', '0')
        if not install_fonts:
            engine.settings.set_value('fonts_mod', '0')
        if args.region and args.region != 'China' and 'auto_copy_gms' not in custom_overrides:
            if getattr(engine.settings, 'auto_copy_gms', '0') == '1':
                print(f'[run_ur_mods] Non-China region ({args.region}) detected -> disabling auto_copy_gms')
                engine.settings.set_value('auto_copy_gms', '0')

    # Explicit user overrides win last
    for k, v in custom_overrides.items():
        engine.settings.set_value(k, v)

    results: list[tuple[str, str]] = []
    critical_failed = False

    try:
        try:
            engine._write_ur_info_rom(rom_dir)
            results.append(('ur_info_rom', 'OK'))
        except Exception as exc:
            print(f'[run_ur_mods] _write_ur_info_rom failed: {exc}')
            results.append(('ur_info_rom', f'WARN ({exc})'))

        # 1. Framework JARs
        enabled_fw = [k for k in FRAMEWORK_KEYS if getattr(engine.settings, k, '0') == '1']
        if enabled_fw:
            staged = engine.move_framework_jars_to_cwd(rom_dir)
            unpacked = engine.unpack_framework_jars_and_classes(rom_dir)
            results.append(('framework:stage_unpack', f'staged={staged}, unpacked={unpacked}'))
            if unpacked <= 0:
                critical_failed = True
            else:
                _run_handlers(FRAMEWORK_KEYS, FRAMEWORK_HANDLERS, rom_dir, 'framework', results)
                try:
                    engine.repack_all_classes(rom_dir)
                    engine.repack_all_jar_files(rom_dir)
                    engine.restore_repacked_jars_to_project(rom_dir)
                    results.append(('framework:repack_restore', 'OK'))
                except Exception as exc:
                    print(f'[run_ur_mods] Framework repack/restore failed: {exc}')
                    results.append(('framework:repack_restore', f'FAILED ({exc})'))
                    critical_failed = True

        # 2. MiuiSystemUI
        enabled_sui = [k for k in SYSTEMUI_KEYS if getattr(engine.settings, k, '0') == '1']
        if enabled_sui:
            engine.export_and_decompile_miui_systemui(rom_dir)
            if os.path.isdir(os.path.join(rom_dir, 'MiuiSystemUI_apk_src')):
                engine.fix_recompile(rom_dir)
                _run_handlers(SYSTEMUI_KEYS, SYSTEMUI_HANDLERS, rom_dir, 'systemui', results)
                ok_build = engine.recompile_miui_systemui(rom_dir)
                ok_restore = engine.restore_recompiled_miui_systemui_to_project(rom_dir, rom_dir) if ok_build else False
                results.append(('systemui:repack_restore', 'OK' if (ok_build and ok_restore) else 'FAILED'))
                if not (ok_build and ok_restore):
                    critical_failed = True
            else:
                results.append(('systemui:decompile', 'SKIPPED/NOT_FOUND'))

        # 3. Settings
        enabled_set = [k for k in SETTINGS_KEYS if getattr(engine.settings, k, '0') == '1']
        if enabled_set:
            engine.export_and_decompile_setting(rom_dir)
            if os.path.isdir(os.path.join(rom_dir, 'Settings_apk_src')):
                _run_handlers(SETTINGS_KEYS, SETTINGS_HANDLERS, rom_dir, 'settings', results)
                ok_build = engine.recompile_setting_apk(rom_dir)
                ok_restore = engine.restore_recompiled_settings_to_project(rom_dir, rom_dir) if ok_build else False
                results.append(('settings:repack_restore', 'OK' if (ok_build and ok_restore) else 'FAILED'))
                if not (ok_build and ok_restore):
                    critical_failed = True
            else:
                results.append(('settings:decompile', 'SKIPPED/NOT_FOUND'))

        # 4. PowerKeeper
        enabled_pk = [k for k in POWERKEEPER_KEYS if getattr(engine.settings, k, '0') == '1']
        if enabled_pk:
            engine.export_and_decompile_powerkeeper(rom_dir)
            if os.path.isdir(os.path.join(rom_dir, 'PowerKeeper_apk_src')):
                _run_handlers(POWERKEEPER_KEYS, POWERKEEPER_HANDLERS, rom_dir, 'powerkeeper', results)
                ok_build = engine.recompile_powerkeeper_apk(rom_dir)
                ok_restore = engine.restore_recompiled_powerkeeper_to_project(rom_dir, rom_dir) if ok_build else False
                results.append(('powerkeeper:repack_restore', 'OK' if (ok_build and ok_restore) else 'FAILED'))
                if not (ok_build and ok_restore):
                    critical_failed = True
            else:
                results.append(('powerkeeper:decompile', 'SKIPPED/NOT_FOUND'))

        # 5. Provision
        enabled_prov = [k for k in PROVISION_KEYS if getattr(engine.settings, k, '0') == '1']
        if enabled_prov:
            engine.export_and_decompile_provision(rom_dir)
            if os.path.isdir(os.path.join(rom_dir, 'Provision_apk_src')):
                _run_handlers(PROVISION_KEYS, PROVISION_HANDLERS, rom_dir, 'provision', results)
                ok_build = engine.recompile_provision_apk(rom_dir)
                ok_restore = engine.restore_recompiled_provision_to_project(rom_dir, rom_dir) if ok_build else False
                results.append(('provision:repack_restore', 'OK' if (ok_build and ok_restore) else 'FAILED'))
                if not (ok_build and ok_restore):
                    critical_failed = True
            else:
                results.append(('provision:decompile', 'SKIPPED/NOT_FOUND'))

        # 6. Post-APK system / prop / media / fonts / debloat passes
        post_passes = (
            ('auto_debloat', engine._maybe_auto_debloat, ()),
            ('auto_move_data_app', engine._maybe_auto_move_data_app, ()),
            ('auto_copy_gms', engine._maybe_auto_copy_gms, ()),
            ('auto_copy_lang', engine._maybe_auto_copy_lang, ()),
            ('auto_copy_q_fix', engine._maybe_auto_q_fix, ()),
            ('auto_add_apk', engine._maybe_auto_add_apk, ()),
            ('auto_copy_media', engine._maybe_auto_copy_media, ()),
            ('fonts_mod', engine._maybe_fonts_mod, ()),
            ('set_1hz', engine._maybe_auto_set_1hz, ()),
            ('real_fps', engine._maybe_auto_real_fps, ()),
            ('fix_AdvancedTexture', engine._maybe_auto_fix_advancedTexture, ()),
            ('fix_nfc', engine._maybe_auto_fix_nfc, ()),
            ('fix_security_theme', engine._maybe_auto_fix_security_theme, ()),
            ('Unlock_MEMC_frc', engine._maybe_auto_Unlock_MEMC_frc, ()),
            ('auto_prop', engine._maybe_auto_prop, ()),
            ('decrypt_rom', engine._maybe_auto_decrypt_rom, (rom_dir, engine.settings)),
        )
        for name, fn, fn_args in post_passes:
            if getattr(engine.settings, name, '0') != '1':
                continue
            try:
                fn(*fn_args)
                results.append((name, 'OK'))
            except Exception as exc:
                print(f'[run_ur_mods] {name} failed: {exc}')
                results.append((name, f'FAILED ({exc})'))
    finally:
        _cleanup_staging_artifacts(rom_dir)

    print('\n=== UR-SOURCE Headless Mod Summary ===')
    for stage, status in results:
        print(f'  - {stage}: {status}')

    return 1 if critical_failed else 0


if __name__ == '__main__':
    sys.exit(main())
