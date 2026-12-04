#!/usr/bin/env python3
"""Tests for headless UR-SOURCE engine, asset hydration, and mock ROM mod pass."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


class TestHeadlessUrMods(unittest.TestCase):
    def test_import_engine_without_tkinter(self):
        code = (
            "import sys; sys.modules['tkinter'] = None; "
            f"sys.path.insert(0, {REPO_ROOT!r}); "
            "from ur_mods import engine; "
            "assert hasattr(engine, 'configure_runtime'); "
            "assert hasattr(engine, '_maybe_fonts_mod')"
        )
        res = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, msg=res.stderr)

    def test_hydrate_app_and_verify_sha(self):
        with tempfile.TemporaryDirectory() as td:
            dst_app = os.path.join(td, 'bin', 'App')
            src_app = os.path.join(REPO_ROOT, 'bin', 'App')
            shutil.copytree(src_app, dst_app)
            # Strip any pre-existing OS* dirs if present
            for name in list(os.listdir(dst_app)):
                if name.startswith('OS'):
                    shutil.rmtree(os.path.join(dst_app, name))

            res = subprocess.run(
                [sys.executable, os.path.join(REPO_ROOT, 'scripts', 'prepare_assets.py'),
                 '--repo-root', td, '--hydrate-app', '--verify-sha'],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            self.assertTrue(os.path.isfile(os.path.join(dst_app, 'OS3_16', 'MIUIFrequentPhrase.apk')))
            self.assertTrue(os.path.isdir(os.path.join(dst_app, 'OS2_15', 'priv-app', 'MIUIGallery')))

            res_clean = subprocess.run(
                [sys.executable, os.path.join(REPO_ROOT, 'scripts', 'prepare_assets.py'),
                 '--repo-root', td, '--cleanup-app'],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_clean.returncode, 0, msg=res_clean.stderr)
            self.assertFalse(os.path.exists(os.path.join(dst_app, 'OS3_16')))

    def test_run_ur_mods_mock_rom_tree_and_gating(self):
        with tempfile.TemporaryDirectory() as td:
            rom_dir = os.path.join(td, 'build', 'baserom', 'images')
            sys_root = os.path.join(rom_dir, 'system', 'system')
            fonts_dir = os.path.join(sys_root, 'fonts')
            selinux_sys = os.path.join(sys_root, 'etc', 'selinux')
            selinux_vnd = os.path.join(rom_dir, 'vendor', 'etc', 'selinux')
            prod_priv = os.path.join(rom_dir, 'product', 'priv-app')
            os.makedirs(fonts_dir, exist_ok=True)
            os.makedirs(selinux_sys, exist_ok=True)
            os.makedirs(selinux_vnd, exist_ok=True)
            os.makedirs(prod_priv, exist_ok=True)

            # Minimal build.prop for _write_ur_info_rom & auto_prop
            with open(os.path.join(sys_root, 'build.prop'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('ro.system.build.version.release=16\n')
            with open(os.path.join(rom_dir, 'vendor', 'build.prop'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('ro.product.vendor.device=houji\n')
            with open(os.path.join(fonts_dir, 'KeepUnrelatedFont.ttf'), 'wb') as f:
                f.write(b'KEEP_ME')
            with open(os.path.join(selinux_sys, 'plat_sepolicy.cil'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('(allow priv_app fuse_device (chr_file (read write)))\n')
            with open(os.path.join(selinux_vnd, 'vendor_sepolicy.cil'), 'w', encoding='utf-8', newline='\n') as f:
                f.write('(allow system_app_34_0 vendor_sysfs_graphics (file (getattr open read)))\n')

            # Copy only tiny config/prop/fonts/debloat into temp repo root? Point --repo-root to REPO_ROOT!
            # Disable heavy APK/framework/media/gms/add_apk handlers for unit test via CUSTOM_SETTINGS,
            # leaving fonts_mod=1, auto_prop=1, real_fps=1, auto_debloat=1 enabled.
            env = dict(os.environ)
            env['INSTALL_MODS'] = 'true'
            env['INSTALL_TOOLBOX'] = 'false'
            env['INSTALL_GMS'] = 'true'
            env['INSTALL_FONTS'] = 'true'
            env['CUSTOM_SETTINGS'] = ','.join([
                'fix_bootloop_a15=0',
                'disable_signature_verification=0',
                'disable_flag_secure=0',
                'fix_theme_reset=0',
                'fix_notification=0',
                'enable_floating_window_all_app=0',
                'increase_number_of_floating_windows=0',
                'wukong_toolbox=0',
                'enhanced_keyboard=0',
                'dark_app_mode=0',
                'enable_cts=0',
                'disable_thermal_brightness=0',
                'allow_apk_downgrade=0',
                'fix_earlier_notification=0',
                'clock_color_style=0',
                'clock_seconds=0',
                'fix_notification_systemui=0',
                'max_fps=0',
                'replace_logo_hyperur=0',
                'screen_never_timeout=0',
                'google_show_up=0',
                'device_spes_info=0',
                'my_device_hero_bg=0',
                'my_account_banner=0',
                'thermal_manager=0',
                'fix_notification_powerkeeper=0',
                'google_services_default=0',
                'auto_move_data_app=0',
                'auto_copy_lang=0',
                'auto_copy_q_fix=0',
                'auto_add_apk=0',
                'auto_copy_media=0',
                'set_1hz=0',
                'fix_AdvancedTexture=0',
                'fix_nfc=0',
                'fix_security_theme=0',
                'Unlock_MEMC_frc=0',
                'decrypt_rom=0',
            ])
            # Run with --region Global so auto_copy_gms is automatically gated off
            res = subprocess.run(
                [sys.executable, os.path.join(REPO_ROOT, 'scripts', 'run_ur_mods.py'),
                 '--repo-root', REPO_ROOT, '--rom-dir', rom_dir, '--region', 'Global'],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            self.assertIn('Non-China region (Global) detected -> disabling auto_copy_gms', res.stdout)
            # Fonts preserved + bin/fonts copied
            with open(os.path.join(fonts_dir, 'KeepUnrelatedFont.ttf'), 'rb') as f:
                self.assertEqual(f.read(), b'KEEP_ME')
            self.assertTrue(os.path.isfile(os.path.join(fonts_dir, 'MiSansVF.ttf')))
            # Real FPS sepolicy patched
            with open(os.path.join(selinux_sys, 'plat_sepolicy.cil'), 'r', encoding='utf-8') as f:
                self.assertIn('proc_stat', f.read())
            # auto_prop applied using UR-SOURCE-Action/bin/prop/build.prop
            self.assertNotIn('[auto_prop] source not found', res.stdout)
            with open(os.path.join(sys_root, 'build.prop'), 'r', encoding='utf-8') as f:
                prop_text = f.read()
                self.assertIn('ro.system.build.version.release=16', prop_text)
                self.assertGreater(len(prop_text.splitlines()), 1)
            # Staging cleaned up
            self.assertFalse(os.path.exists(os.path.join(rom_dir, 'Source')))
            self.assertFalse(os.path.exists(os.path.join(rom_dir, 'APKEditor.jar')))

    def test_fetch_gms_validates_zip_and_rejects_corrupt(self):
        import json
        import pathlib
        import zipfile
        from scripts import prepare_assets

        with tempfile.TemporaryDirectory() as td:
            src_dir = os.path.join(td, 'src_assets')
            repo_dir = os.path.join(td, 'repo')
            os.makedirs(src_dir, exist_ok=True)
            os.makedirs(os.path.join(repo_dir, 'bin'), exist_ok=True)

            valid_apk = os.path.join(src_dir, 'PrebuiltGmail.apk')
            with zipfile.ZipFile(valid_apk, 'w') as zf:
                zf.writestr('AndroidManifest.xml', b'A' * 4096)

            cfg = {
                'default_base_url': pathlib.Path(src_dir).as_uri(),
                'files': [
                    {
                        'path': 'bin/gms/product/app/Gmail/Gmail.apk',
                        'asset_name': 'PrebuiltGmail.apk',
                        'min_size': 100,
                    }
                ],
            }
            with open(os.path.join(repo_dir, 'bin', 'external_gms.json'), 'w', encoding='utf-8') as f:
                json.dump(cfg, f)

            rc_ok = prepare_assets.fetch_gms(repo_dir, region='China')
            self.assertEqual(rc_ok, 0)
            dst_apk = os.path.join(repo_dir, 'bin', 'gms', 'product', 'app', 'Gmail', 'Gmail.apk')
            self.assertTrue(os.path.isfile(dst_apk))

            # Now replace source with corrupt non-ZIP bytes and remove dst to force re-download
            os.remove(dst_apk)
            with open(valid_apk, 'wb') as f:
                f.write(b'<html>Not Found</html>' * 20)
            rc_bad = prepare_assets.fetch_gms(repo_dir, region='China')
            self.assertEqual(rc_bad, 1)
            self.assertFalse(os.path.exists(dst_apk))


if __name__ == '__main__':
    unittest.main()
