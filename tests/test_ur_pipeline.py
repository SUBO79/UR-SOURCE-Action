#!/usr/bin/env python3
"""Unit tests for the headless pure-UR-SOURCE pipeline (scripts/ur_pipeline.py)."""

from __future__ import annotations

import builtins
import importlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class TestUrPipeline(unittest.TestCase):
    def test_headless_import_without_tkinter(self) -> None:
        real_import = builtins.__import__

        def blocking_import(name, *args, **kwargs):
            if name == "tkinter" or name.startswith("tkinter."):
                raise ModuleNotFoundError("No module named 'tkinter'")
            return real_import(name, *args, **kwargs)

        builtins.__import__ = blocking_import
        try:
            mod = importlib.import_module("scripts.ur_pipeline")
            importlib.reload(mod)
            self.assertTrue(hasattr(mod, "run_pipeline"))
            self.assertTrue(hasattr(mod, "build_lpmake_command"))
        finally:
            builtins.__import__ = real_import

    def test_write_ur_info_rom_writes_four_lines_to_project_root(self) -> None:
        from scripts.ur_pipeline import write_ur_info_rom

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "rom"
            source = proj / "Source"
            odm_prop = source / "odm" / "etc" / "build.prop"
            sys_prop = source / "system" / "system" / "build.prop"
            odm_prop.parent.mkdir(parents=True, exist_ok=True)
            sys_prop.parent.mkdir(parents=True, exist_ok=True)

            odm_prop.write_text(
                "\n".join([
                    "ro.product.odm.brand=Xiaomi",
                    "ro.product.odm.device=fuxi",
                    "ro.product.odm.model=2211133C",
                    "ro.product.odm.marketname=Xiaomi 13",
                    "ro.mi.os.version.incremental=OS3.0.310.0.WMCCNXM",
                ]) + "\n",
                encoding="utf-8",
            )
            sys_prop.write_text(
                "ro.system.build.version.release=16\n",
                encoding="utf-8",
            )

            ok, meta = write_ur_info_rom(source)
            self.assertTrue(ok)
            self.assertEqual(meta["device"], "fuxi")

            fw_file = proj / "HyperUR_firmware.txt"
            self.assertTrue(fw_file.is_file())
            lines = fw_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                lines,
                [
                    "Codename=fuxi",
                    "Device name=Xiaomi 13",
                    "MI version=OS3.0.310.0.WMCCNXM",
                    "Android release=16",
                ],
            )
            self.assertIn(b"\r\n", (proj / "HyperUR_firmware.txt").read_bytes())

    def test_consolidate_to_images_keeps_payload_and_logical_partitions(self) -> None:
        from scripts.ur_pipeline import consolidate_to_images

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "rom"
            source = proj / "Source"
            source.mkdir(parents=True, exist_ok=True)

            keep_files = ["payload.bin", "system.img", "vendor.img", "product.img", "mi_ext.img", "odm.img"]
            move_files = ["boot.img", "vbmeta.img", "vbmeta_system.img", "dtbo.img", "recovery.img"]
            for fname in keep_files + move_files:
                (source / fname).write_bytes(b"test")

            moved = consolidate_to_images(source)
            self.assertEqual(moved, len(move_files))

            images_dir = proj / "images"
            for fname in move_files:
                self.assertTrue((images_dir / fname).is_file(), f"Expected {fname} in images/")
                self.assertFalse((source / fname).exists(), f"{fname} should be moved out of Source/")
            for fname in keep_files:
                self.assertTrue((source / fname).is_file(), f"{fname} should remain in Source/")
                self.assertFalse((images_dir / fname).exists(), f"{fname} should not be in images/")

    def test_build_lpmake_command_and_device_overrides(self) -> None:
        from scripts.ur_pipeline import (
            DEVICE_SUPER_SIZE_OVERRIDES,
            build_lpmake_command,
            resolve_super_config,
        )

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "rom"
            source = proj / "Source"
            out_dir = proj / "Output"
            source.mkdir(parents=True, exist_ok=True)
            out_dir.mkdir(parents=True, exist_ok=True)

            (proj / "HyperUR_firmware.txt").write_text("Codename=houji\n", encoding="utf-8")
            (out_dir / "system.img").write_bytes(b"\x00" * 4096)
            (out_dir / "vendor.img").write_bytes(b"\x00" * 8192)

            group, size = resolve_super_config(proj, source, ["system", "vendor"], out_dir)
            self.assertEqual(size, DEVICE_SUPER_SIZE_OVERRIDES["houji"])

            cmd = build_lpmake_command(
                part_list=["system", "vendor"],
                input_dir=out_dir,
                output_dir=out_dir,
                group_name=group,
                super_size=size,
                super_type=2,
                sparse=True,
            )
            self.assertEqual(cmd[0], "lpmake")
            self.assertIn("--virtual-ab", cmd)
            self.assertIn("--sparse", cmd)
            self.assertIn(f"super:{size}", cmd)
            self.assertIn(f"{group}_a:{size}", cmd)
            self.assertIn(f"{group}_b:{size}", cmd)
            self.assertIn(f"system_a:readonly:4096:{group}_a", cmd)
            self.assertIn(f"vendor_b:readonly:0:{group}_b", cmd)

    def test_resolve_super_config_uses_cached_payload_metadata_after_payload_deleted(self) -> None:
        from scripts.ur_pipeline import resolve_super_config
        from src.core.utils import JsonEdit

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "rom"
            source = proj / "Source"
            out_dir = proj / "Output"
            (source / "config").mkdir(parents=True, exist_ok=True)
            out_dir.mkdir(parents=True, exist_ok=True)

            # Simulate payload.bin already deleted, with metadata cached in parts_info
            JsonEdit(str(source / "config" / "parts_info")).write({
                "payload_super_info": {
                    "name": "qti_dynamic_partitions",
                    "physical_size": 9663676416,
                }
            })
            (out_dir / "system.img").write_bytes(b"\x00" * 4096)

            group, size = resolve_super_config(proj, source, ["system"], out_dir)
            self.assertEqual(group, "qti_dynamic_partitions")
            self.assertEqual(size, 9663676416)

    def test_prepare_flashable_dir_removes_recovery_and_source_and_copies_flash_files(self) -> None:
        from scripts.ur_pipeline import prepare_flashable_dir

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "rom"
            (proj / "images").mkdir(parents=True, exist_ok=True)
            (proj / "Source").mkdir(parents=True, exist_ok=True)
            (proj / "HyperUR").mkdir(parents=True, exist_ok=True)
            (proj / "images" / "recovery.img").write_bytes(b"rec")
            (proj / "images" / "vbmeta.img").write_bytes(b"vbm")
            (proj / "Source" / "dummy.txt").write_text("x", encoding="utf-8")
            (proj / "HyperUR" / "super.img").write_bytes(b"sup")
            (proj / "lf_sample.bat").write_bytes(b"@echo off\necho hi\n")

            prepare_flashable_dir(proj, repo_root=REPO_ROOT)

            self.assertFalse((proj / "images" / "recovery.img").exists())
            self.assertTrue((proj / "images" / "vbmeta.img").is_file())
            self.assertFalse((proj / "Source").exists())
            self.assertTrue((proj / "UR_Flashing_Tool_Windows.bat").is_file())
            bat_bytes = (proj / "UR_Flashing_Tool_Windows.bat").read_bytes()
            self.assertIn(b"\r\n", bat_bytes)
            self.assertEqual(bat_bytes.count(b"\n"), bat_bytes.count(b"\r\n"))
            self.assertEqual((proj / "lf_sample.bat").read_bytes(), b"@echo off\r\necho hi\r\n")
            self.assertTrue((proj / "images" / "cust.img").is_file())
            self.assertFalse((proj / "cust.img").exists())
            self.assertTrue((proj / "META-INF").is_dir())

    def test_disable_vbmeta_calls_pack_vbmeta_with_valid_signature(self) -> None:
        from unittest.mock import patch
        from scripts.ur_pipeline import disable_vbmeta
        from src.core import vbmeta_pack

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"
            source.mkdir(parents=True, exist_ok=True)
            # Missing vbmeta.img -> returns None without error
            self.assertIsNone(disable_vbmeta(source))

            # Present vbmeta.img -> calls pack_vbmeta(stock_vbmeta) with valid signature
            vbm = source / "vbmeta.img"
            vbm.write_bytes(b"AVB0")
            with patch.object(vbmeta_pack, "pack_vbmeta", wraps=lambda p: p) as mock_pack:
                res = disable_vbmeta(source)
                self.assertEqual(res, str(vbm))
                mock_pack.assert_called_once_with(str(vbm))

    def test_avbtool_help_succeeds(self) -> None:
        avbtool = REPO_ROOT / "bin" / "vbmeta" / "avbtool.py"
        self.assertTrue(avbtool.is_file())
        proc = subprocess.run(
            [sys.executable, str(avbtool), "--help"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_framework_mods_headless_import_and_config(self) -> None:
        from scripts.ur_pipeline import load_framework_mod_config

        real_import = builtins.__import__

        def blocking_import(name, *args, **kwargs):
            if name == "tkinter" or name.startswith("tkinter."):
                raise ModuleNotFoundError("No module named 'tkinter'")
            return real_import(name, *args, **kwargs)

        builtins.__import__ = blocking_import
        try:
            mod = importlib.import_module("src.core.framework_mods")
            importlib.reload(mod)
            self.assertEqual(len(mod.FRAMEWORK_MOD_KEYS), 12)
        finally:
            builtins.__import__ = real_import

        enabled = load_framework_mod_config(repo_root=REPO_ROOT)
        self.assertEqual(len(enabled), 12)
        self.assertIn("disable_signature_verification", enabled)
        self.assertIn("wukong_toolbox", enabled)

    def test_framework_mods_end_to_end_jar_cycle(self) -> None:
        import shutil
        import zipfile
        from src.core.framework_mods import run_framework_mods

        if not shutil.which("java") or not shutil.which("jar"):
            self.skipTest("java/jar not available on PATH")

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        self.assertTrue(smali_jar.is_file())

        def _make_jar(out_jar: Path, smali_rel_to_content: dict[str, str]) -> None:
            with tempfile.TemporaryDirectory() as build_tmp:
                smali_dir = Path(build_tmp) / "smali"
                jar_stage = Path(build_tmp) / "stage"
                jar_stage.mkdir(parents=True, exist_ok=True)
                for rel, content in smali_rel_to_content.items():
                    p = smali_dir / rel
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(content, encoding="utf-8", newline="\n")
                dex_out = jar_stage / "classes.dex"
                r1 = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(smali_dir), "-o", str(dex_out), "--api", "33"],
                    capture_output=True, text=True,
                )
                self.assertEqual(r1.returncode, 0, r1.stderr)
                out_jar.parent.mkdir(parents=True, exist_ok=True)
                r2 = subprocess.run(
                    ["jar", "cfM", str(out_jar), "-C", str(jar_stage), "."],
                    capture_output=True, text=True,
                )
                self.assertEqual(r2.returncode, 0, r2.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "rom"
            source = proj / "Source"
            sys_fw = source / "system" / "system" / "framework"
            ext_fw = source / "system_ext" / "framework"
            odm_prop = source / "odm" / "etc" / "build.prop"
            sys_prop = source / "system" / "system" / "build.prop"
            odm_prop.parent.mkdir(parents=True, exist_ok=True)
            sys_prop.parent.mkdir(parents=True, exist_ok=True)
            odm_prop.write_text("ro.system.build.version.release=16\n", encoding="utf-8")
            sys_prop.write_text("ro.control_privapp_permissions=enforce\n", encoding="utf-8")

            dummy_class = (
                ".class public Lcom/example/Dummy;\n"
                ".super Ljava/lang/Object;\n"
                ".method public constructor <init>()V\n"
                "    .locals 0\n"
                "    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n"
                "    return-void\n"
                ".end method\n"
            )
            pms_utils = (
                ".class public Lcom/android/server/pm/PackageManagerServiceUtils;\n"
                ".super Ljava/lang/Object;\n"
                ".method public static checkDowngrade(Ljava/lang/Object;)V\n"
                "    .locals 1\n"
                "    const/4 v0, 0x1\n"
                "    return-void\n"
                ".end method\n"
            )
            _make_jar(sys_fw / "framework.jar", {"com/example/Dummy.smali": dummy_class})
            _make_jar(sys_fw / "services.jar", {"com/android/server/pm/PackageManagerServiceUtils.smali": pms_utils})
            _make_jar(ext_fw / "miui-framework.jar", {"com/example/Dummy.smali": dummy_class})
            _make_jar(ext_fw / "miui-services.jar", {"com/example/Dummy.smali": dummy_class})

            applied = run_framework_mods(
                proj,
                ["disable_flag_secure", "fix_notification", "allow_apk_downgrade", "wukong_toolbox"],
            )
            self.assertEqual(
                applied,
                ["disable_flag_secure", "fix_notification", "wukong_toolbox", "allow_apk_downgrade"],
            )

            # 1. All 4 JARs restored with valid classes.dex
            for jar_path in (
                sys_fw / "framework.jar",
                sys_fw / "services.jar",
                ext_fw / "miui-framework.jar",
                ext_fw / "miui-services.jar",
            ):
                self.assertTrue(jar_path.is_file(), f"Missing restored {jar_path}")
                with zipfile.ZipFile(jar_path, "r") as zf:
                    self.assertIn("classes.dex", zf.namelist())

            # 2. wukong_toolbox merged into Source/system_ext (NOT proj/system_ext)
            self.assertTrue((source / "system_ext" / "priv-app" / "HyperUR" / "UR_manager.apk").is_file())
            self.assertTrue((source / "system_ext" / "etc" / "permissions" / "privapp-permissions-ur.xml").is_file())
            self.assertFalse((proj / "system_ext").exists())

            # 3. build.prop updated cleanly
            bp_text = sys_prop.read_text(encoding="utf-8")
            self.assertIn("ro.control_privapp_permissions=log", bp_text)
            self.assertIn("ro.product.ur_device=ur_global", bp_text)

            # 4. Temp unpacked dirs & staging jars cleaned up
            for stale in ("framework_unpacked", "services_unpacked", "miui_framework_unpacked", "miui_services_unpacked", "framework.jar", "services.jar", "smali.jar", "baksmali.jar"):
                self.assertFalse((source / stale).exists(), f"Stale staging artifact left behind: {stale}")

    def test_apk_mods_headless_import_and_config(self) -> None:
        from scripts.ur_pipeline import load_apk_mod_config

        real_import = builtins.__import__

        def blocking_import(name, *args, **kwargs):
            if name == "tkinter" or name.startswith("tkinter."):
                raise ModuleNotFoundError("No module named 'tkinter'")
            return real_import(name, *args, **kwargs)

        builtins.__import__ = blocking_import
        try:
            mod = importlib.import_module("src.core.apk_mods")
            importlib.reload(mod)
            self.assertEqual(len(mod.SYSTEMUI_MOD_KEYS), 7)
            self.assertEqual(len(mod.SETTINGS_MOD_KEYS), 7)
            self.assertEqual(len(mod.POWERKEEPER_MOD_KEYS), 7)
            self.assertEqual(len(mod.JOYOSE_MOD_KEYS), 1)
            self.assertEqual(len(mod.PROVISION_MOD_KEYS), 2)
            self.assertEqual(mod.CONTACTS_MOD_KEYS, ("contacts_glass",))
            self.assertEqual(mod.MMS_MOD_KEYS, ("mms_glass",))
            self.assertEqual(
                mod.PLUGIN_MOD_KEYS,
                ("plugin_slider_percent", "plugin_liquid_glass", "plugin_media_blur"),
            )
        finally:
            builtins.__import__ = real_import

        cfg = load_apk_mod_config(repo_root=REPO_ROOT)
        self.assertEqual(len(cfg["systemui"]), 7)
        self.assertEqual(len(cfg["settings"]), 7)
        self.assertEqual(len(cfg["powerkeeper"]), 7)
        self.assertEqual(cfg["joyose"], ["max_fps"])
        self.assertEqual(len(cfg["provision"]), 2)
        self.assertIn("replace_logo_hyperur", cfg["provision"])
        self.assertEqual(cfg["contacts"], ["contacts_glass"])
        self.assertEqual(cfg["mms"], ["mms_glass"])
        self.assertEqual(
            cfg["plugin"],
            ["plugin_slider_percent", "plugin_liquid_glass", "plugin_media_blur"],
        )

    def test_apk_mods_handlers_and_apkeditor_launch(self) -> None:
        import shutil
        import shutil
        from src.core import apk_mods

        # 1. Verify APKEditor.jar launches cleanly under local Java
        if shutil.which("java"):
            apk_editor = REPO_ROOT / "bin" / "apktool" / "APKEditor.jar"
            proc = subprocess.run(
                ["java", "-jar", str(apk_editor), "-v"],
                capture_output=True, text=True,
            )
            combined = proc.stdout + proc.stderr
            self.assertIn("APKEditor", combined)

        # 2. Verify key APK handlers on synthetic decompiled trees
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"

            # SystemUI: fix_recompile + _stage_systemui_force_max_fps + _handle_fix_notification_systemui
            sysui_src = source / "MiuiSystemUI_apk_src"
            styles = sysui_src / "resources" / "package_1" / "res" / "values" / "styles.xml"
            styles.parent.mkdir(parents=True, exist_ok=True)
            styles.write_text('<resources><item name="x">@style/null</item></resources>\n', encoding="utf-8")
            notif_smali = sysui_src / "smali" / "classes" / "com" / "android" / "systemui" / "statusbar" / "notification" / "utils" / "NotificationUtil.smali"
            notif_smali.parent.mkdir(parents=True, exist_ok=True)
            notif_smali.write_text("    sget-boolean v0, Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z\n", encoding="utf-8")

            apk_mods.fix_recompile(str(source))
            self.assertIn("@null", styles.read_text(encoding="utf-8"))
            self.assertNotIn("@style/null", styles.read_text(encoding="utf-8"))

            self.assertTrue(apk_mods._stage_systemui_force_max_fps(str(sysui_src)))
            staged_fps = sysui_src / "smali" / "classes" / "com" / "android" / "systemui" / "util" / "ForceMaxFps.smali"
            self.assertTrue(staged_fps.is_file())
            self.assertIn("Lcom/android/systemui/util/ForceMaxFps;", staged_fps.read_text(encoding="utf-8"))

            apk_mods._handle_fix_notification_systemui(str(source), None)
            self.assertIn("Lmiui/hyperur/Build;->IS_UR_BUILD:Z", notif_smali.read_text(encoding="utf-8"))
            self.assertTrue((sysui_src / "smali" / "classes" / "miui" / "hyperur" / "Build.smali").is_file())

            # PowerKeeper: _handle_thermal_manager + _handle_fix_notification_powerkeeper
            pk_src = source / "PowerKeeper_apk_src"
            pk_cls = pk_src / "smali" / "classes" / "com" / "miui" / "powerkeeper" / "PowerKeeperApplication.smali"
            pk_cls.parent.mkdir(parents=True, exist_ok=True)
            pk_cls.write_text("    sget-boolean v1, Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z\n", encoding="utf-8")

            apk_mods._handle_thermal_manager(str(source), None)
            self.assertTrue((pk_src / "smali" / "classes" / "com" / "thermalzk" / "ThermalHook.smali").is_file())

            apk_mods._handle_fix_notification_powerkeeper(str(source), None)
            self.assertIn("Lmiui/hyperur/Build;->IS_UR_BUILD:Z", pk_cls.read_text(encoding="utf-8"))
            self.assertTrue((pk_src / "smali" / "classes" / "miui" / "hyperur" / "Build.smali").is_file())

            # Settings: _handle_replace_logo_hyperur + _handle_my_device_hero_bg (A15)
            settings_src = source / "Settings_apk_src"
            logo_target = settings_src / "resources" / "package_1" / "res" / "layout" / "miui_version_card.xml"
            logo_target.parent.mkdir(parents=True, exist_ok=True)
            logo_target.write_text("<old/>\n", encoding="utf-8")

            apk_mods._handle_replace_logo_hyperur(str(source), None)
            self.assertNotEqual(logo_target.read_text(encoding="utf-8"), "<old/>\n")

            import xml.etree.ElementTree as ET

            hero_layout = settings_src / "resources" / "package_1" / "res" / "layout" / "layout_my_device_bg.xml"
            hero_layout.write_text(
                "<?xml version='1.0' encoding='utf-8' ?>\n"
                '<com.android.settings.device.RenderViewLayout android:id="@id/renderViewLayout" '
                'xmlns:android="http://schemas.android.com/apk/res/android" />\n',
                encoding="utf-8",
            )
            my_device_smali = (
                settings_src / "smali" / "classes" / "com" / "android" / "settings" / "device" / "MiuiMyDeviceSettings.smali"
            )
            my_device_smali.parent.mkdir(parents=True, exist_ok=True)
            my_device_smali.write_text(
                ".method private startRuntimeShader()V\n"
                "    .registers 2\n"
                "    const/4 v0, 0x1\n"
                "    return-void\n"
                ".end method\n",
                encoding="utf-8",
            )

            apk_mods._handle_my_device_hero_bg(str(source), None)
            patched_xml = hero_layout.read_text(encoding="utf-8")
            self.assertIn("com.android.settings.device.UrHeroBgView", patched_xml)
            self.assertIn("@id/renderViewLayout", patched_xml)
            self.assertNotIn("@id/bgEffectView", patched_xml)
            ET.fromstring(patched_xml)
            patched_smali = my_device_smali.read_text(encoding="utf-8")
            self.assertIn("return-void", patched_smali)
            self.assertNotIn("const/4 v0, 0x1", patched_smali)

            # Cleanup staging removes temp *_apk_src dirs
            apk_mods.cleanup_apk_staging(source)
            self.assertFalse(sysui_src.exists())
            self.assertFalse(pk_src.exists())
            self.assertFalse(settings_src.exists())

    def test_system_mods_headless_import_and_config(self) -> None:
        from scripts.ur_pipeline import load_system_mod_config

        real_import = builtins.__import__

        def blocking_import(name, *args, **kwargs):
            if name == "tkinter" or name.startswith("tkinter."):
                raise ModuleNotFoundError("No module named 'tkinter'")
            return real_import(name, *args, **kwargs)

        builtins.__import__ = blocking_import
        try:
            mod = importlib.import_module("src.core.system_mods")
            importlib.reload(mod)
            self.assertEqual(len(mod.SYSTEM_MOD_KEYS), 15)
        finally:
            builtins.__import__ = real_import

        enabled = load_system_mod_config(repo_root=REPO_ROOT)
        self.assertEqual(len(enabled), 15)
        self.assertIn("auto_debloat", enabled)
        self.assertIn("auto_copy_gms", enabled)
        self.assertIn("auto_prop", enabled)

    def test_system_mods_end_to_end(self) -> None:
        from src.core.system_mods import run_system_mods

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"
            # system/system
            sys_root = source / "system" / "system"
            (sys_root / "etc" / "init" / "hw").mkdir(parents=True, exist_ok=True)
            (sys_root / "etc" / "selinux").mkdir(parents=True, exist_ok=True)
            (sys_root / "etc" / "init" / "hw" / "init.rc").write_text("# stock init\n", encoding="utf-8")
            (sys_root / "etc" / "selinux" / "plat_sepolicy.cil").write_text(
                "(allow priv_app fuse_device (chr_file (read write)))\n", encoding="utf-8"
            )
            (sys_root / "etc" / "selinux" / "plat_file_contexts").write_text(
                "/system/bin/app_process u:object_r:zygote_exec:s0\n", encoding="utf-8"
            )
            (sys_root / "build.prop").write_text(
                "ro.control_privapp_permissions=enforce\n", encoding="utf-8"
            )
            (source / "config").mkdir(parents=True, exist_ok=True)
            (source / "config" / "system_file_contexts").write_text("/ u:object_r:system_file:s0\n", encoding="utf-8")

            # odm, product, vendor, mi_ext
            (source / "odm" / "etc").mkdir(parents=True, exist_ok=True)
            (source / "odm" / "etc" / "build.prop").write_text("ro.product.odm.device=fuxi\n", encoding="utf-8")

            (source / "product" / "etc" / "device_features").mkdir(parents=True, exist_ok=True)
            (source / "product" / "etc" / "build.prop").write_text(
                "persist.sys.background_blur_supported=false\n", encoding="utf-8"
            )
            (source / "product" / "etc" / "device_features" / "fuxi.xml").write_text(
                '<features>\n    <integer name="defaultFps">60</integer>\n'
                '    <integer-array name="fpsList">\n        <item>120</item>\n        <item>60</item>\n    </integer-array>\n'
                '</features>\n',
                encoding="utf-8",
            )
            # pangu NFC
            (source / "product" / "pangu" / "system" / "etc").mkdir(parents=True, exist_ok=True)
            (source / "product" / "pangu" / "system" / "etc" / "nfc.conf").write_text("nfc=1\n", encoding="utf-8")
            # debloat target (cn.google.services.xml removed; stock GMS privapp XMLs preserved)
            (source / "product" / "etc" / "permissions").mkdir(parents=True, exist_ok=True)
            (source / "product" / "etc" / "permissions" / "cn.google.services.xml").write_text("<x/>\n", encoding="utf-8")
            (source / "product" / "etc" / "permissions" / "privapp-permissions-google.xml").write_text("<x/>\n", encoding="utf-8")
            (source / "product" / "etc" / "permissions" / "com.google.android.gms.xml").write_text("<x/>\n", encoding="utf-8")
            (source / "product" / "etc" / "sysconfig").mkdir(parents=True, exist_ok=True)
            (source / "product" / "etc" / "sysconfig" / "Google-Config-v2.xml").write_text("<x/>\n", encoding="utf-8")
            (source / "system_ext" / "etc" / "permissions").mkdir(parents=True, exist_ok=True)
            (source / "system_ext" / "etc" / "permissions" / "privapp-permissions-google.xml").write_text("<x/>\n", encoding="utf-8")
            # vendor & mi_ext
            (source / "vendor" / "etc" / "selinux").mkdir(parents=True, exist_ok=True)
            (source / "vendor" / "build.prop").write_text("ro.vendor.test=1\n", encoding="utf-8")
            (source / "vendor" / "etc" / "selinux" / "vendor_sepolicy.cil").write_text(
                "(allow priv_app_35_0 tmpfs (file (read)))\n", encoding="utf-8"
            )
            (source / "mi_ext" / "etc").mkdir(parents=True, exist_ok=True)
            (source / "mi_ext" / "etc" / "build.prop").write_text(
                "ro.miui.support.system.app.uninstall.v2=true\nro.test=1\n", encoding="utf-8"
            )

            applied = run_system_mods(
                source,
                [
                    "auto_debloat",
                    "auto_move_data_app",
                    "auto_copy_q_fix",
                    "set_1hz",
                    "real_fps",
                    "fix_AdvancedTexture",
                    "fix_nfc",
                    "fix_security_theme",
                    "Unlock_MEMC_frc",
                    "auto_prop",
                ],
                cleanup_heavy_bins=False,
            )
            self.assertEqual(len(applied), 10)
            self.assertFalse((source / "product" / "etc" / "permissions" / "cn.google.services.xml").exists())
            self.assertTrue((source / "product" / "etc" / "permissions" / "privapp-permissions-google.xml").is_file())
            self.assertTrue((source / "product" / "etc" / "permissions" / "com.google.android.gms.xml").is_file())
            self.assertTrue((source / "product" / "etc" / "sysconfig" / "Google-Config-v2.xml").is_file())
            self.assertTrue((source / "system_ext" / "etc" / "permissions" / "privapp-permissions-google.xml").is_file())
            self.assertTrue((sys_root / "bin" / "q_fix").is_file())
            self.assertIn("fuxi", (sys_root / "etc" / "init" / "hw" / "init.rc").read_text(encoding="utf-8"))
            self.assertIn("q_fix_exec", (source / "config" / "system_file_contexts").read_text(encoding="utf-8"))
            xml_out = (source / "product" / "etc" / "device_features" / "fuxi.xml").read_text(encoding="utf-8")
            self.assertIn('<integer name="defaultFps">120</integer>', xml_out)
            self.assertIn("<item>1</item>", xml_out)
            self.assertIn("vendor_sysfs_graphics", (sys_root / "etc" / "selinux" / "plat_sepolicy.cil").read_text(encoding="utf-8"))
            self.assertIn("vendor_sysfs_graphics", (source / "vendor" / "etc" / "selinux" / "vendor_sepolicy.cil").read_text(encoding="utf-8"))
            self.assertIn("persist.sys.background_blur_supported=true", (source / "product" / "etc" / "build.prop").read_text(encoding="utf-8"))
            self.assertTrue((sys_root / "etc" / "nfc.conf").is_file())
            self.assertFalse((source / "product" / "pangu").exists())
            self.assertNotIn("ro.miui.support.system.app.uninstall.v2", (source / "mi_ext" / "etc" / "build.prop").read_text(encoding="utf-8"))
            self.assertIn("ro.vendor.media.video.frc.support=true", (source / "vendor" / "build.prop").read_text(encoding="utf-8"))
            sys_bp = (sys_root / "build.prop").read_text(encoding="utf-8")
            self.assertIn("ro.product.ur_device=ur_global", sys_bp)
            self.assertIn("ro.control_privapp_permissions=log", sys_bp)

    def test_powerkeeper_four_new_mods_and_smali_compile(self) -> None:
        import base64
        import hashlib
        import json
        import shutil
        import shutil
        from src.core import apk_mods

        # 1. Synthetic PowerKeeper tree: verify all 4 new mods + dynamic R8 scan + idempotency
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"
            pk_src = source / "PowerKeeper_apk_src"
            smali_cls = pk_src / "smali" / "classes"
            assets = pk_src / "root" / "assets"

            # R8 obfuscated class NOT in static _UR_POWERKEEPER_CLASSES (like A16 p/o.smali)
            obf = smali_cls / "p" / "o.smali"
            obf.parent.mkdir(parents=True, exist_ok=True)
            obf.write_text(
                ".class public Lp/o;\n.super Ljava/lang/Object;\n"
                ".method public static x()Z\n"
                "    .locals 1\n"
                "    sget-boolean v0, Lmiui/os/Build;->IS_INTERNATIONAL_BUILD:Z\n"
                "    const-string v0, \"CN\"\n"
                "    return v0\n"
                ".end method\n",
                encoding="utf-8",
            )

            # Assets: smartfps, overlay/international/local.config, local.config + md5, abnormal_consume, base.config
            smart_cfg = assets / "smartfps" / "amethyst" / "fps_local.config"
            smart_cfg.parent.mkdir(parents=True, exist_ok=True)
            smart_payload = {
                "fps_smart_group": {"list60": "com.google.android.apps.maps,com.ss.android.ugc.aweme"},
                "fps_top_video_pkg": "com.google.android.youtube",
                "low_fps_group": {"lowFpsSwitch": "true", "blacklistAtyName_camera": "foo"},
                "input_audio_group": {"inputSwitch": True, "audioSwitch": True, "audio_list60": "com.tencent.mm"},
                "fps_top_short_video_pkg": {"shortVideoSwitch": "true", "pkgName": "com.zhiliaoapp.musically"},
                "full_screen_fps_group": {"full_screen": "com.qiyi.video", "video_lower_fps": "com.miui.video"},
                "tp_idle_pkg": "com.android.chrome",
            }
            smart_cfg.write_bytes(base64.encodebytes(json.dumps(smart_payload).encode("utf-8")))

            intl_cfg = assets / "overlay" / "international" / "local.config"
            intl_cfg.parent.mkdir(parents=True, exist_ok=True)
            intl_cfg.write_bytes(
                base64.encodebytes(
                    json.dumps(
                        {
                            "fps_group": {"list60": "com.google.android.apps.maps"},
                            "fps_smart_group": {"list60": "com.google.android.dialer"},
                            "fps_top_video_pkg": "com.google.android.youtube",
                            "tp_idle_pkg": "com.facebook.katana",
                        }
                    ).encode("utf-8")
                )
            )

            local_cfg = assets / "local.config"
            local_cfg.write_bytes(
                base64.encodebytes(json.dumps({"feature_list": [], "app_list": []}).encode("utf-8"))
            )
            (assets / "local.config.md5").write_text("00000000000000000000000000000000  md5_checklist\n", encoding="utf-8")

            abnormal_cfg = assets / "abnormal_consume.config"
            abnormal_cfg.write_text(
                json.dumps({"app_list": json.dumps([{"app_name": "android", "policy_list": []}])}),
                encoding="utf-8",
            )

            base_cfg = assets / "union_power" / "common" / "base.config"
            base_cfg.parent.mkdir(parents=True, exist_ok=True)
            base_cfg.write_bytes(
                base64.encodebytes(
                    json.dumps({"clear_unactive_music_apps": {"fucSwitch": "true", "param": "x"}}).encode("utf-8")
                )
            )

            # Run handlers (twice to verify idempotency)
            for _ in range(2):
                apk_mods._handle_fix_notification_powerkeeper(str(source), None)
                apk_mods._handle_disable_cloud_powerkeeper(str(source), None)
                apk_mods._handle_unlock_smart_fps(str(source), None)
                apk_mods._handle_anti_kill_powerkeeper(str(source), None)
                apk_mods._handle_disable_telemetry_powerkeeper(str(source), None)

            # Dynamic R8 scan patched e/e.smali IS_INTERNATIONAL_BUILD without clobbering "CN"
            obf_out = obf.read_text(encoding="utf-8")
            self.assertIn("Lmiui/hyperur/Build;->IS_UR_BUILD:Z", obf_out)
            self.assertIn('"CN"', obf_out)

            # Smart FPS configs cleared 60Hz lists while preserving tp_idle_pkg (LTPO idle)
            smart_out, _ = apk_mods._pk_read_maybe_b64_json(str(smart_cfg))
            self.assertEqual(smart_out["fps_smart_group"]["list60"], "")
            self.assertEqual(smart_out["fps_top_video_pkg"], "")
            self.assertEqual(smart_out["low_fps_group"]["lowFpsSwitch"], "false")
            self.assertEqual(smart_out["fps_top_short_video_pkg"]["shortVideoSwitch"], "false")
            self.assertEqual(smart_out["tp_idle_pkg"], "com.android.chrome")

            intl_out, _ = apk_mods._pk_read_maybe_b64_json(str(intl_cfg))
            self.assertEqual(intl_out["fps_group"]["list60"], "")
            self.assertEqual(intl_out["fps_smart_group"]["list60"], "")
            self.assertEqual(intl_out["fps_top_video_pkg"], "")
            self.assertEqual(intl_out["tp_idle_pkg"], "com.facebook.katana")

            # Anti-kill whitelists & MD5 refresh
            abn_outer = json.loads(abnormal_cfg.read_text(encoding="utf-8"))
            abn_names = {x["app_name"] for x in json.loads(abn_outer["app_list"])}
            self.assertIn("com.zing.zalo", abn_names)
            self.assertIn("org.telegram.messenger", abn_names)

            loc_out, _ = apk_mods._pk_read_maybe_b64_json(str(local_cfg))
            loc_names = {x["app_name"] for x in loc_out["app_list"]}
            self.assertIn("com.zing.zalo", loc_names)
            self.assertIn("com.facebook.orca", loc_names)
            expected_md5 = hashlib.md5(local_cfg.read_bytes()).hexdigest()
            self.assertTrue((assets / "local.config.md5").read_text(encoding="utf-8").startswith(expected_md5))

            base_out, _ = apk_mods._pk_read_maybe_b64_json(str(base_cfg))
            self.assertEqual(base_out["clear_unactive_music_apps"]["fucSwitch"], "false")

        # 2. Real A15 & A16 PowerKeeper smali verification + smali.jar DEX compilation
        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        if not (shutil.which("java") and smali_jar.is_file()):
            return

        real_targets = (
            "com/miui/powerkeeper/cloudcontrol/CloudUpdateJobService.smali",
            "com/miui/powerkeeper/cloudcontrol/HttpUtils.smali",
            "com/miui/powerkeeper/statemachine/DisplayFrameSetting.smali",
            "com/miui/powerkeeper/feedbackcontrol/ThermalManager.smali",
            "com/miui/powerkeeper/camera/KillCameraReceiver.smali",
            "com/miui/powerkeeper/statemachine/ForceDozeController.smali",
            "com/miui/powerkeeper/statemachine/PowerStateMachine.smali",
            "com/miui/powerkeeper/powerchecker/PowerCheckerController.smali",
            "com/miui/powerkeeper/tracker/TrackerManager$PrivacyPolicy.smali",
            "com/miui/powerkeeper/feedbackcontrol/ThermalLogUploader.smali",
            "com/miui/powerkeeper/resource/bigdata/resourcelight/GreenifyService.smali",
            "com/miui/powerkeeper/resource/bigdata/resourcelight/PowerOnetrackManager.smali",
            "com/miui/powerkeeper/dfs/fault/FaultReporter.smali",
            "com/miui/powerkeeper/unionpower/powerseg/BpfDataReceiver.smali",
            "e/e.smali",
            "e/f.smali",
            "f/c.smali",
            "p/o.smali",
        )

        for ver_name in ("PowerKeeper_A15_apk_src", "PowerKeeper_A16_apk_src"):
            real_root = REPO_ROOT.parent / ver_name
            if not real_root.is_dir():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "Source"
                pk_src = source / "PowerKeeper_apk_src"
                dst_cls = pk_src / "smali" / "classes"
                copied = 0
                for rel in real_targets:
                    src_f = real_root / "smali" / "classes" / rel
                    if src_f.is_file():
                        dst_f = dst_cls / rel
                        dst_f.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src_f, dst_f)
                        copied += 1
                self.assertGreaterEqual(copied, 10, f"Too few real smali files copied for {ver_name}")

                # Apply max_fps twice (verify idempotency) + all 4 new mods + upgraded fix_notification_powerkeeper
                apk_mods._handle_max_fps(str(source), None)
                apk_mods._handle_max_fps(str(source), None)
                apk_mods._handle_unlock_smart_fps(str(source), None)
                apk_mods._handle_fix_notification_powerkeeper(str(source), None)
                apk_mods._handle_disable_cloud_powerkeeper(str(source), None)
                apk_mods._handle_anti_kill_powerkeeper(str(source), None)
                apk_mods._handle_disable_telemetry_powerkeeper(str(source), None)

                # Verify DisplayFrameSetting has ALL 3 ForceMaxFps hooks + UnlockSmartFps
                dfs_txt = (dst_cls / "com/miui/powerkeeper/statemachine/DisplayFrameSetting.smali").read_text(
                    encoding="utf-8"
                )
                self.assertEqual(dfs_txt.count("# force_max_fps_patched_v2"), 1)
                self.assertEqual(dfs_txt.count("# force_max_fps_str_patched_v1"), 1)
                self.assertEqual(dfs_txt.count("# force_max_fps_internal_patched_v1"), 1)
                self.assertEqual(dfs_txt.count("ForceMaxFps;->isForceMaxFps"), 3)
                self.assertIn("# UnlockSmartFps: lift 60Hz caps", dfs_txt)

                # Verify ThermalManager has getDisplayCtrlCode()I + thermal dialog thresholds patched
                tm_txt = (dst_cls / "com/miui/powerkeeper/feedbackcontrol/ThermalManager.smali").read_text(
                    encoding="utf-8"
                )
                self.assertEqual(tm_txt.count("# force_max_fps_display_ctrl_patched_v1"), 1)
                self.assertEqual(tm_txt.count("# force_max_fps_thermal_patched_v2"), 1)
                self.assertEqual(tm_txt.count("# force_max_fps_bench_thermal_patched_v2"), 1)

                # Assemble all patched smali files into a real DEX via smali.jar
                out_dex = Path(tmp) / f"{ver_name}.dex"
                proc = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(dst_cls), "-o", str(out_dex)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"smali.jar failed for {ver_name}:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}",
                )
                self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0)

    def test_systemui_redivision_runs_on_os2_a15(self) -> None:
        import contextlib
        import io
        import shutil
        import zipfile
        import shutil
        from src.core import apk_mods

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        rediv_jar = REPO_ROOT / "bin" / "redivision" / "redivision.jar"
        if not (shutil.which("java") and smali_jar.is_file() and rediv_jar.is_file()):
            return

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"
            sys_prop = source / "system" / "system" / "build.prop"
            sys_prop.parent.mkdir(parents=True, exist_ok=True)
            sys_prop.write_text(
                "ro.build.version.sdk=35\n"
                "ro.build.version.release=15\n"
                "ro.mi.os.version.incremental=OS2.0.10.0.VNBCNXM\n",
                encoding="utf-8",
            )

            # Build a minimal valid classes.dex via smali.jar
            smali_dir = Path(tmp) / "dummy_smali"
            cls_file = smali_dir / "com" / "example" / "Dummy.smali"
            cls_file.parent.mkdir(parents=True, exist_ok=True)
            cls_file.write_text(
                ".class public Lcom/example/Dummy;\n"
                ".super Ljava/lang/Object;\n"
                ".method public constructor <init>()V\n"
                "    .locals 0\n"
                "    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n"
                "    return-void\n"
                ".end method\n",
                encoding="utf-8",
            )
            dex_path = Path(tmp) / "classes.dex"
            r = subprocess.run(
                ["java", "-jar", str(smali_jar), "a", str(smali_dir), "-o", str(dex_path)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 0, r.stderr)

            apk_path = source / "system_ext" / "priv-app" / "MiuiSystemUI" / "MiuiSystemUI.apk"
            apk_path.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(apk_path, "w", compression=zipfile.ZIP_STORED) as zf:
                zf.write(dex_path, "classes.dex")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                apk_mods.export_and_decompile_miui_systemui(str(source))
            out = buf.getvalue()
            self.assertIn("Phát hiện ROM Android 15 (OS2)", out)
            self.assertIn("Đã thay thế MiuiSystemUI.apk bằng MiuiSystemUI_redivision.apk", out)

    def test_fonts_mod_nothingsvn_profiles(self) -> None:
        from src.core.system_mods import apply_fonts_mod

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fonts_src = root / "fonts_src"
            # Build synthetic nothingsvn Fonts tree
            for rel, data in (
                ("HyperOS/MiSansLatinVF.ttf", b"new_latin"),
                ("HyperOS/MiSansVF.ttf", b"new_vf"),
                ("HyperOS/MiSansVF_Overlay.ttf", b"new_overlay"),
                ("HyperOS/NotoColorEmoji.ttf", b"new_emoji"),
                ("HyperOS/Roboto-Regular.ttf", b"new_roboto"),
                ("HyperOS/A14/MiSansLatinVF.ttf", b"a14_latin"),
                ("HyperOS/A14/MiSansVF.ttf", b"a14_vf"),
                ("HyperOS/A14/NotoColorEmoji.ttf", b"a14_emoji"),
                ("HyperOS/A14/Roboto-Regular.ttf", b"a14_roboto"),
                ("MIUI/fonts.xml", b"<familyset/>"),
                ("MIUI/MiSansVF.ttf", b"miui_vf"),
                ("MIUI/NotoColorEmoji.ttf", b"miui_emoji"),
            ):
                p = fonts_src / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)

            # 1. HyperOS A15 China -> system/system/fonts (5) + product/fonts (4)
            w_a15 = root / "rom_a15"
            (w_a15 / "system" / "system" / "fonts").mkdir(parents=True, exist_ok=True)
            (w_a15 / "product").mkdir(parents=True, exist_ok=True)
            (w_a15 / "system" / "system" / "build.prop").write_text(
                "ro.mi.os.version.incremental=OS2.0.215.0.VMCCNXM\n"
                "ro.build.version.release=15\n",
                encoding="utf-8",
            )
            (w_a15 / "system" / "system" / "fonts" / "MiSansVF.ttf").write_bytes(b"old_vf")
            (w_a15 / "system" / "system" / "fonts" / "KeepOther.ttf").write_bytes(b"keep")
            cnt_a15 = apply_fonts_mod(str(w_a15), source=str(fonts_src))
            self.assertEqual(cnt_a15, 9)
            self.assertEqual((w_a15 / "system" / "system" / "fonts" / "MiSansVF.ttf").read_bytes(), b"new_vf")
            self.assertEqual((w_a15 / "system" / "system" / "fonts" / "KeepOther.ttf").read_bytes(), b"keep")
            self.assertEqual((w_a15 / "product" / "fonts" / "NotoColorEmoji.ttf").read_bytes(), b"a14_emoji")
            self.assertFalse((w_a15 / "product" / "fonts" / "MiSansVF_Overlay.ttf").exists())

            # 2. HyperOS A13 China -> system/system/fonts (5) ONLY, no product/fonts
            w_a13 = root / "rom_a13"
            (w_a13 / "system" / "system" / "fonts").mkdir(parents=True, exist_ok=True)
            (w_a13 / "product").mkdir(parents=True, exist_ok=True)
            (w_a13 / "system" / "system" / "build.prop").write_text(
                "ro.mi.os.version.incremental=OS1.0.5.0.TMCCNXM\n"
                "ro.build.version.release=13\n",
                encoding="utf-8",
            )
            cnt_a13 = apply_fonts_mod(str(w_a13), source=str(fonts_src))
            self.assertEqual(cnt_a13, 5)
            self.assertFalse((w_a13 / "product" / "fonts").exists())

            # 3. MIUI China -> system/system/etc/fonts.xml + system/system/fonts (2)
            w_miui = root / "rom_miui"
            (w_miui / "system" / "system" / "fonts").mkdir(parents=True, exist_ok=True)
            (w_miui / "system" / "system" / "build.prop").write_text(
                "ro.miui.ui.version.name=V14.0.8.0.TMCCNXM\n"
                "ro.build.version.release=13\n",
                encoding="utf-8",
            )
            cnt_miui = apply_fonts_mod(str(w_miui), source=str(fonts_src))
            self.assertEqual(cnt_miui, 3)
            self.assertEqual((w_miui / "system" / "system" / "etc" / "fonts.xml").read_bytes(), b"<familyset/>")
            self.assertEqual((w_miui / "system" / "system" / "fonts" / "MiSansVF.ttf").read_bytes(), b"miui_vf")

            # 4. Global ROM -> skipped (0)
            w_global = root / "rom_global"
            (w_global / "system" / "system" / "fonts").mkdir(parents=True, exist_ok=True)
            (w_global / "product").mkdir(parents=True, exist_ok=True)
            (w_global / "system" / "system" / "build.prop").write_text(
                "ro.mi.os.version.incremental=OS2.0.10.0.VMCMIXM\n"
                "ro.miui.build.region=global\n"
                "ro.build.version.release=15\n",
                encoding="utf-8",
            )
            cnt_global = apply_fonts_mod(str(w_global), source=str(fonts_src))
            self.assertEqual(cnt_global, 0)
            self.assertFalse((w_global / "product" / "fonts").exists())

    def test_sync_ddevice_metadata_writes_normalized_android_ver(self) -> None:
        from scripts.ur_pipeline import sync_ddevice_metadata

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sync_ddevice_metadata(
                {
                    "device": "aurora",
                    "mi_incremental": "OS3.0.308.0.WNACNXM",
                    "android_release": "16.0",
                },
                repo_root=root,
            )
            ddir = root / "bin" / "ddevice"
            self.assertEqual((ddir / "device.txt").read_text(encoding="utf-8").strip(), "AURORA")
            self.assertEqual((ddir / "rom_code.txt").read_text(encoding="utf-8").strip(), "OS3.0.308.0.WNACNXM")
            self.assertEqual((ddir / "android_ver.txt").read_text(encoding="utf-8").strip(), "16")
            self.assertEqual((ddir / "androidver.txt").read_text(encoding="utf-8").strip(), "16")

    def test_upload_rom_api_delete_similar_files_preserves_different_rom_versions(self) -> None:
        from unittest.mock import MagicMock, patch

        stubs = {}
        for mod_name in (
            "googleapiclient",
            "googleapiclient.discovery",
            "googleapiclient.http",
            "google",
            "google.auth",
            "google.auth.transport",
            "google.auth.transport.requests",
        ):
            if mod_name not in sys.modules:
                stubs[mod_name] = MagicMock()

        with patch.dict(sys.modules, stubs):
            import upload_rom_api

            deleted_ids: list[str] = []
            service = MagicMock()
            service.files.return_value.list.return_value.execute.return_value = {
                "files": [
                    {"id": "1", "name": "HyperUR_AURORA_OS3.0.308.0.WNACNXM_16_05122026.zip"},
                    {"id": "2", "name": "HyperUR_AURORA_OS3.0.308.0.WNACNXM_16_06122026.zip"},
                    {"id": "3", "name": "HyperUR_AURORA_OS3.0.309.0.WNACNXM_16_06122026.zip"},
                    {"id": "4", "name": "HyperUR_AURORA_OS3.0.307.0.WNACNXM_16_01122026.zip"},
                ]
            }
            service.files.return_value.delete.side_effect = (
                lambda fileId: deleted_ids.append(fileId) or MagicMock()
            )

            upload_rom_api.delete_similar_files(
                service,
                "folder123",
                "HyperUR_AURORA_OS3.0.308.0.WNACNXM_16_06122026.zip",
            )
            self.assertEqual(deleted_ids, ["1", "2"])

    def test_build_prop_no_modem_drain_and_ur_bridge_smali_valid(self) -> None:
        bp_text = (REPO_ROOT / "bin" / "prop" / "build.prop").read_text(encoding="utf-8")
        for forbidden in (
            "ro.ril.disable.power.collapse=1",
            "dalvik.vm.heapsize=256m",
            "ro.sys.fw.bg_apps_limit=",
            "debug.hwui.render_dirty_regions=false",
            "ro.ril.hsxpa=",
            "ro.ril.gprsclass=",
            "ro.config.hw_fast_dormancy=",
        ):
            self.assertNotIn(forbidden, bp_text, f"Harmful/obsolete prop still present: {forbidden}")
        for required in (
            "ro.product.ur_device=ur_global",
            "ro.miui.has_gmscore=1",
            "persist.traced.enable=0",
            "persist.sys.fuse.passthrough.enable=true",
            "ro.miui.support_miui_ime_bottom=1",
        ):
            self.assertIn(required, bp_text, f"Missing expected prop: {required}")

        bridge_smali = (
            REPO_ROOT / "bin" / "wukong_toolbox" / "framework" / "com" / "ur" / "manager" / "UrFrameworkBridge.smali"
        )
        bridge_text = bridge_smali.read_text(encoding="utf-8")
        self.assertIn(
            ":cond_a5\n    invoke-static {v5, v2}, Lcom/ur/manager/UrFrameworkBridge;->releaseProvider(Ljava/lang/Object;Ljava/lang/Object;)V\n\n    return-object p1",
            bridge_text,
        )

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        with tempfile.TemporaryDirectory() as tmp:
            out_dex = Path(tmp) / "bridge.dex"
            proc = subprocess.run(
                ["java", "-jar", str(smali_jar), "a", str(bridge_smali), "-o", str(out_dex)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"smali.jar failed on UrFrameworkBridge.smali:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}",
            )
            self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0)

    def test_joyose_max_fps_patch_and_real_a15_a16_smali_compile(self) -> None:
        import shutil
        import shutil
        from src.core import apk_mods

        # 1. Context parameter register parser edge cases
        self.assertEqual(
            apk_mods._find_context_param_reg(
                ".method public static synthetic a(Ljava/lang/String;ILandroid/content/Context;)V"
            ),
            "p2",
        )
        self.assertEqual(
            apk_mods._find_context_param_reg(
                ".method private static j(Landroid/content/Context;Ljava/lang/String;I)V"
            ),
            "p0",
        )
        self.assertEqual(
            apk_mods._find_context_param_reg(
                ".method public i(Landroid/content/Context;Ljava/lang/String;I)V"
            ),
            "p1",
        )
        self.assertEqual(
            apk_mods._find_context_param_reg(
                ".method private static wide(J[Ljava/lang/String;Landroid/content/Context;)V"
            ),
            "p3",
        )

        # 2. _find_joyose_apk partition discovery & graceful skip when absent
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"
            source.mkdir(parents=True, exist_ok=True)
            self.assertIsNone(apk_mods._find_joyose_apk(str(source)))
            # Absent Joyose.apk -> run_apk_mods skips cleanly without raising
            applied = apk_mods.run_apk_mods(source, {"joyose": ["max_fps"]})
            self.assertEqual(applied, {})

            apk_file = source / "product" / "app" / "Joyose" / "Joyose.apk"
            apk_file.parent.mkdir(parents=True, exist_ok=True)
            apk_file.write_bytes(b"PK\x03\x04")
            self.assertEqual(apk_mods._find_joyose_apk(str(source)), str(apk_file))

        # 3. Synthetic Joyose tree + idempotency
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"
            j_src = source / "Joyose_apk_src"
            cls_dir = j_src / "smali" / "classes" / "com" / "xiaomi" / "joyose" / "utils"
            cls_dir.mkdir(parents=True, exist_ok=True)

            (cls_dir / "w.smali").write_text(
                ".class public abstract Lcom/xiaomi/joyose/utils/w;\n"
                ".super Ljava/lang/Object;\n"
                ".method public static f(Landroid/content/Context;Ljava/lang/String;FI)V\n"
                "    .locals 6\n"
                "    const-string v0, \"SmartPhoneTag_MiDFUtils\"\n"
                "    const-string v1, \"/data/system/mcd/df\"\n"
                "    return-void\n"
                ".end method\n"
                ".method public static g(Landroid/content/Context;Ljava/lang/String;II)V\n"
                "    .locals 6\n"
                "    const-string v0, \"/data/system/mcd/df\"\n"
                "    return-void\n"
                ".end method\n",
                encoding="utf-8",
            )
            (cls_dir / "h.smali").write_text(
                ".class public Ls0/h;\n"
                ".super Ljava/lang/Object;\n"
                ".method public i(Landroid/content/Context;Ljava/lang/String;I)V\n"
                "    .locals 4\n"
                "    const-string p1, \"/data/system/mcd/dfi\"\n"
                "    return-void\n"
                ".end method\n",
                encoding="utf-8",
            )
            (cls_dir / "q.smali").write_text(
                ".class public abstract Lcom/xiaomi/joyose/utils/q;\n"
                ".super Ljava/lang/Object;\n"
                ".method static constructor <clinit>()V\n"
                "    .locals 1\n"
                "    const-string v0, \"sys/kernel/fpsgo/fstb/fstb_fps_list\"\n"
                "    return-void\n"
                ".end method\n"
                ".method public static g(Landroid/content/Context;Ljava/lang/String;II)V\n"
                "    .locals 1\n"
                "    return-void\n"
                ".end method\n"
                ".method public static h(Landroid/content/Context;Ljava/lang/String;II)V\n"
                "    .locals 0\n"
                "    return-void\n"
                ".end method\n",
                encoding="utf-8",
            )
            (cls_dir / "k.smali").write_text(
                ".class public abstract Lcom/xiaomi/joyose/utils/k;\n"
                ".super Ljava/lang/Object;\n"
                ".method public static synthetic a(Ljava/lang/String;ILandroid/content/Context;)V\n"
                "    .locals 2\n"
                "    const-string v0, \"com.xiaomi.joyose.OVERRIDE_GAME_FRESHRATE\"\n"
                "    return-void\n"
                ".end method\n",
                encoding="utf-8",
            )

            apk_mods._handle_max_fps_joyose(str(source), None)
            first_pass = {f.name: f.read_text(encoding="utf-8") for f in cls_dir.glob("*.smali")}
            # Second run must be a complete no-op (idempotent)
            apk_mods._handle_max_fps_joyose(str(source), None)
            second_pass = {f.name: f.read_text(encoding="utf-8") for f in cls_dir.glob("*.smali")}
            self.assertEqual(first_pass, second_pass)

            self.assertIn("Lcom/xiaomi/joyose/utils/ForceMaxFps;", first_pass["ForceMaxFps.smali"])
            self.assertEqual(first_pass["w.smali"].count("# ur_joyose_max_fps"), 2)
            self.assertIn("move-object/from16 p1, v0", first_pass["w.smali"])
            self.assertEqual(first_pass["h.smali"].count("# ur_joyose_max_fps"), 1)
            self.assertIn("move-object/from16 p2, v0", first_pass["h.smali"])
            self.assertEqual(first_pass["q.smali"].count("# ur_joyose_max_fps"), 2)
            self.assertIn(".locals 1", first_pass["q.smali"].split(".method public static h(")[1])
            self.assertEqual(first_pass["k.smali"].count("# ur_joyose_max_fps"), 1)
            self.assertIn("move-object/from16 v0, p2", first_pass["k.smali"])

        # 4. Real A15 & A16 Joyose smali verification + smali.jar DEX compilation
        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        if not (shutil.which("java") and smali_jar.is_file()):
            return

        real_sets = (
            (
                "Joyose_A15_apk_src",
                (
                    "com/xiaomi/joyose/utils/u.smali",
                    "q0/h.smali",
                    "com/xiaomi/joyose/utils/o.smali",
                    "com/xiaomi/joyose/utils/i.smali",
                ),
            ),
            (
                "Joyose_A16_apk_src",
                (
                    "com/xiaomi/joyose/utils/w.smali",
                    "s0/h.smali",
                    "com/xiaomi/joyose/utils/q.smali",
                    "com/xiaomi/joyose/utils/k.smali",
                ),
            ),
        )

        for ver_name, rel_files in real_sets:
            real_root = REPO_ROOT.parent / ver_name
            if not real_root.is_dir():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "Source"
                j_src = source / "Joyose_apk_src"
                dst_cls = j_src / "smali" / "classes"
                for rel in rel_files:
                    src_f = real_root / "smali" / "classes" / rel
                    self.assertTrue(src_f.is_file(), f"Missing real Joyose file: {src_f}")
                    dst_f = dst_cls / rel
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)

                apk_mods._handle_max_fps_joyose(str(source), None)
                # Verify every target got patched on first run and stays untouched on second run
                self.assertEqual(apk_mods._patch_joyose_midf_utils(str(j_src)), 0)
                self.assertEqual(apk_mods._patch_joyose_dfi_monitor(str(j_src)), 0)
                self.assertEqual(apk_mods._patch_joyose_mtk_target_fps(str(j_src)), 0)
                self.assertEqual(apk_mods._patch_joyose_override_game_freshrate(str(j_src)), 0)

                midf_text = (dst_cls / rel_files[0]).read_text(encoding="utf-8")
                dfi_text = (dst_cls / rel_files[1]).read_text(encoding="utf-8")
                mtk_text = (dst_cls / rel_files[2]).read_text(encoding="utf-8")
                ovr_text = (dst_cls / rel_files[3]).read_text(encoding="utf-8")
                self.assertEqual(midf_text.count("# ur_joyose_max_fps"), 2, ver_name)
                self.assertEqual(dfi_text.count("# ur_joyose_max_fps"), 1, ver_name)
                self.assertEqual(mtk_text.count("# ur_joyose_max_fps"), 2, ver_name)
                self.assertEqual(ovr_text.count("# ur_joyose_max_fps"), 1, ver_name)

                # Assemble all patched Joyose classes + ForceMaxFps into DEX with smali.jar
                out_dex = Path(tmp) / f"{ver_name}_patched.dex"
                proc = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(dst_cls), "-o", str(out_dex)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"smali.jar failed on {ver_name}:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}",
                )
                self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0, ver_name)

    def test_framework_dex_overflow_triggers_redivision_and_retry(self) -> None:
        """Verify DEX 64K overflow skips only the overflowing classes dir, cleans
        all *_unpacked dirs, runs real redivision.jar on the overflowing JAR, and
        retries framework mods cleanly end-to-end.
        """
        import zipfile
        from unittest import mock

        from src.core import framework_mods as fm

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        rediv_jar = REPO_ROOT / "bin" / "redivision" / "redivision.jar"
        self.assertTrue(smali_jar.is_file())
        self.assertTrue(rediv_jar.is_file())

        def _make_jar(dest_jar: Path, class_name: str) -> None:
            dest_jar.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory() as tmp_build:
                sm_dir = Path(tmp_build) / "smali"
                sm_file = sm_dir / f"{class_name}.smali"
                sm_file.parent.mkdir(parents=True, exist_ok=True)
                sm_file.write_text(
                    f".class public L{class_name};\n"
                    ".super Ljava/lang/Object;\n"
                    ".method public constructor <init>()V\n"
                    "    .locals 1\n"
                    "    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n"
                    "    return-void\n"
                    ".end method\n",
                    encoding="utf-8",
                )
                dex_out = Path(tmp_build) / "classes.dex"
                r = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(sm_dir), "-o", str(dex_out), "--api", "33"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(r.returncode, 0, r.stderr)
                with zipfile.ZipFile(dest_jar, "w") as zf:
                    zf.write(dex_out, "classes.dex")

        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "rom"
            src = proj / "Source"
            _make_jar(src / "system" / "system" / "framework" / "framework.jar", "com/example/FwDummy")
            _make_jar(src / "system_ext" / "framework" / "miui-services.jar", "com/example/MiuiSvcDummy")

            real_subproc_run = fm.subprocess.run
            real_redivide = fm.redivide_framework_jar
            events: list[str] = []
            overflow_injected = {"done": False}
            other_dex_assembled_pass1 = {"ok": False}

            def _wrapped_run(cmd, *args, **kwargs):
                cmd_list = [str(c) for c in cmd] if isinstance(cmd, (list, tuple)) else [str(cmd)]
                if (
                    len(cmd_list) >= 5
                    and cmd_list[2].endswith("smali.jar")
                    and cmd_list[3] == "a"
                ):
                    smali_target = cmd_list[4]
                    if (
                        "miui_services_unpacked" in smali_target
                        and not overflow_injected["done"]
                    ):
                        overflow_injected["done"] = True
                        events.append("injected_overflow_miui_services")
                        return subprocess.CompletedProcess(
                            cmd,
                            1,
                            stdout="",
                            stderr="Caused by: Unsigned short value out of range: 65536",
                        )
                    res = real_subproc_run(cmd, *args, **kwargs)
                    if "framework_unpacked" in smali_target and res.returncode == 0:
                        other_dex_assembled_pass1["ok"] = True
                    return res
                return real_subproc_run(cmd, *args, **kwargs)

            def _wrapped_redivide(source_dir, jar_name, limit=fm.FRAMEWORK_REDIVISION_LIMIT):
                # All *_unpacked dirs must already be cleaned before redivision runs
                for dname in fm._UNPACKED_DIR_TO_JAR:
                    self.assertFalse((Path(source_dir) / dname).exists(), f"{dname} was not deleted before redivision")
                events.append(f"redivide:{jar_name}")
                return real_redivide(source_dir, jar_name, limit=limit)

            handler_calls = {"count": 0}

            def _fake_handler(work_dir, settings):
                handler_calls["count"] += 1
                events.append(f"mod_pass_{handler_calls['count']}")

            with (
                mock.patch.object(fm.subprocess, "run", side_effect=_wrapped_run),
                mock.patch.object(fm, "redivide_framework_jar", side_effect=_wrapped_redivide),
                mock.patch.object(fm, "_handle_disable_flag_secure", side_effect=_fake_handler),
            ):
                applied = fm.run_framework_mods(proj, ["disable_flag_secure"])

            self.assertEqual(applied, ["disable_flag_secure"])
            self.assertTrue(other_dex_assembled_pass1["ok"], "Other classes should continue repacking on pass 1")
            self.assertEqual(handler_calls["count"], 2, "Framework mods must re-run after redivision")
            self.assertEqual(
                events,
                [
                    "mod_pass_1",
                    "injected_overflow_miui_services",
                    "redivide:miui-services.jar",
                    "mod_pass_2",
                ],
            )
            self.assertTrue((src / "system" / "system" / "framework" / "framework.jar").is_file())
            self.assertTrue((src / "system_ext" / "framework" / "miui-services.jar").is_file())
            for dname in fm._UNPACKED_DIR_TO_JAR:
                self.assertFalse((src / dname).exists())

    def test_settings_device_spes_info_real_a15_a16_smali_compile(self) -> None:
        """Verify _patch_device_basic_info_presenter patches both real Settings A15
        (v0/v5/.locals 7->8) and A16 (v1/v6/.locals 8->9) cleanly and assembles to DEX.
        """
        import shutil
        from src.core import apk_mods

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        self.assertTrue(smali_jar.is_file())

        cases = [
            ("Settings_A15_apk_src", "v0", "v5", ".locals 8"),
            ("Settings_A16_apk_src", "v1", "v6", ".locals 9"),
        ]
        found_any = False
        for folder_name, exp_str_reg, exp_card_reg, exp_locals in cases:
            src_file = (
                REPO_ROOT.parent
                / folder_name
                / "smali"
                / "classes3"
                / "com"
                / "android"
                / "settings"
                / "device"
                / "DeviceBasicInfoPresenter.smali"
            )
            if not src_file.is_file():
                continue
            found_any = True
            with tempfile.TemporaryDirectory() as tmp:
                settings_dir = Path(tmp) / "Settings_apk_src"
                dst_cls = settings_dir / "smali" / "classes3"
                dst_file = dst_cls / "com" / "android" / "settings" / "device" / "DeviceBasicInfoPresenter.smali"
                dst_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst_file)

                apk_mods._patch_device_basic_info_presenter(str(settings_dir))

                patched = dst_file.read_text(encoding="utf-8")
                self.assertIn("# device_spes_cpu_patched", patched, folder_name)
                self.assertIn("# getlinenum_patched", patched, folder_name)
                self.assertIn(exp_locals, patched, folder_name)
                self.assertIn(f'const-string {exp_str_reg}, "ro.soc.model"', patched, folder_name)
                self.assertIn(
                    f"invoke-virtual {{{exp_card_reg}, {exp_str_reg}}}, "
                    "Lcom/android/settings/device/DeviceCardInfo;->setValue(Ljava/lang/String;)V",
                    patched,
                    folder_name,
                )
                self.assertIn(
                    f"invoke-virtual {{{exp_card_reg}, {exp_str_reg}}}, "
                    "Lcom/android/settings/device/DeviceCardInfo;->setKey(Ljava/lang/String;)V",
                    patched,
                    folder_name,
                )

                # Idempotent re-run must not double-patch
                apk_mods._patch_device_basic_info_presenter(str(settings_dir))
                self.assertEqual(dst_file.read_text(encoding="utf-8"), patched, folder_name)

                # Real DEX assembly with smali.jar
                out_dex = Path(tmp) / f"{folder_name}.dex"
                proc = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(dst_cls), "-o", str(out_dex), "--api", "33"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"smali.jar failed for {folder_name}:\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}",
                )
                self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0, folder_name)

        if not found_any:
            self.skipTest("Local Settings_A15_apk_src / Settings_A16_apk_src not present")

    def test_android17_powerkey_enable_gemini_and_keystore_spi_smali_compile(self) -> None:
        """Verify enable_cts/enable_gemini patches A17 PowerKeyRule.onMiuiLongPress(Object, J)V
        and _patch_androidkeystore_spi_wukong preserves move-result-object, compiling cleanly to DEX.
        """
        import re
        import shutil
        from src.core import framework_mods as fm

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        self.assertTrue(smali_jar.is_file())

        a17_powerkey = (
            REPO_ROOT.parent
            / "frameworkA17"
            / "miui_services_unpacked"
            / "smali_classes"
            / "com"
            / "android"
            / "server"
            / "input"
            / "shortcut"
            / "singlekeyrule"
            / "PowerKeyRule.smali"
        )
        a17_ks_spi = (
            REPO_ROOT.parent
            / "frameworkA17"
            / "framework_unpacked"
            / "smali_classes3"
            / "android"
            / "security"
            / "keystore2"
            / "AndroidKeyStoreSpi.smali"
        )
        if not (a17_powerkey.is_file() and a17_ks_spi.is_file()):
            self.skipTest("Local frameworkA17 directory not present")

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "rom"
            pk_cls = proj / "Source" / "miui_services_unpacked" / "smali_classes"
            pk_dst = pk_cls / "com" / "android" / "server" / "input" / "shortcut" / "singlekeyrule" / "PowerKeyRule.smali"
            pk_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a17_powerkey, pk_dst)

            fm._handle_enable_cts(str(proj), fm._SettingsStub(["enable_cts"]))
            pk_txt = pk_dst.read_text(encoding="utf-8")
            self.assertIn("hyperur_gemini", pk_txt)
            self.assertIn("hyperur_cts", pk_txt)
            self.assertIn(".method protected onMiuiLongPress(Ljava/lang/Object;J)V", pk_txt)
            self.assertIn("OriginalPowerKeyRuleBridge;->onKeyGesture(Ljava/lang/Object;)V", pk_txt)

            out_pk_dex = Path(tmp) / "powerkey_a17.dex"
            p1 = subprocess.run(
                ["java", "-jar", str(smali_jar), "a", str(pk_cls), "-o", str(out_pk_dex), "--api", "33"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p1.returncode, 0, f"PowerKeyRule smali failed:\n{p1.stderr}")

            ks_cls = proj / "Source" / "framework_unpacked" / "smali_classes3"
            ks_dst = ks_cls / "android" / "security" / "keystore2" / "AndroidKeyStoreSpi.smali"
            ks_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a17_ks_spi, ks_dst)

            self.assertTrue(fm._patch_androidkeystore_spi_wukong(str(ks_dst)))
            ks_txt = ks_dst.read_text(encoding="utf-8")
            self.assertIn(
                "maybePatchKeyEntryResponse(Ljava/lang/String;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;\n\n    move-result-object v1",
                ks_txt,
            )
            self.assertIn(
                "maybeSwapLoadedKey(Ljava/lang/String;Ljava/security/Key;)Ljava/security/Key;\n\n    move-result-object v0",
                ks_txt,
            )

            out_ks_dex = Path(tmp) / "keystore_spi_a17.dex"
            p2 = subprocess.run(
                ["java", "-jar", str(smali_jar), "a", str(ks_cls), "-o", str(out_ks_dex), "--api", "33"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p2.returncode, 0, f"AndroidKeyStoreSpi smali failed:\n{p2.stderr}")

    def test_android17_build_mutable_spoof_fields_and_pm_hook_smali_compile(self) -> None:
        """Verify A17 Build / Build$VERSION spoof fields lose ACC_FINAL (so ART API 37
        allows Field.set in UrInstrumentationHook.setPropValue) and UrPackageManagerHook
        with PIXEL_2026_* compiles cleanly to DEX via smali.jar.
        """
        import re
        import shutil
        from src.core import framework_mods as fm

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        pm_hook = (
            REPO_ROOT
            / "bin"
            / "wukong_toolbox"
            / "framework"
            / "com"
            / "ur"
            / "manager"
            / "UrPackageManagerHook.smali"
        )
        self.assertTrue(smali_jar.is_file())
        self.assertTrue(pm_hook.is_file())

        pm_txt = pm_hook.read_text(encoding="utf-8")
        self.assertIn("com.google.android.feature.PIXEL_2026_EXPERIENCE", pm_txt)
        self.assertIn("com.google.android.feature.PIXEL_2026_MIDYEAR_EXPERIENCE", pm_txt)

        build_fields = ("BRAND", "MANUFACTURER", "DEVICE", "PRODUCT", "MODEL", "FINGERPRINT", "ID", "TAGS", "TYPE")

        # 1. Synthetic unit check + _find_smali_relpath must ignore non-android/os/Build.smali
        with tempfile.TemporaryDirectory() as tmp:
            fw = Path(tmp) / "framework_unpacked"
            decoy = fw / "smali_classes" / "miui" / "os" / "Build.smali"
            decoy.parent.mkdir(parents=True, exist_ok=True)
            decoy.write_text(".class public Lmiui/os/Build;\n.field public static final MODEL:Ljava/lang/String;\n", encoding="utf-8")

            real_b = fw / "smali_classes3" / "android" / "os" / "Build.smali"
            real_b.parent.mkdir(parents=True, exist_ok=True)
            real_b.write_text(
                ".class public Landroid/os/Build;\n"
                ".super Ljava/lang/Object;\n"
                ".field public static final whitelist BOARD:Ljava/lang/String;\n"
                ".field public static final whitelist BRAND:Ljava/lang/String;\n"
                ".field public static final whitelist MODEL:Ljava/lang/String;\n"
                ".field public static final whitelist FINGERPRINT:Ljava/lang/String;\n",
                encoding="utf-8",
            )
            found = fm._find_smali_relpath(str(fw), "android/os/Build.smali")
            self.assertEqual(Path(found).resolve(), real_b.resolve())
            self.assertTrue(fm._patch_build_mutable_spoof_fields_wukong(found, build_fields))
            # Idempotent on second call
            self.assertFalse(fm._patch_build_mutable_spoof_fields_wukong(found, build_fields))
            patched_txt = real_b.read_text(encoding="utf-8")
            self.assertIn(".field public static whitelist BRAND:Ljava/lang/String;", patched_txt)
            self.assertIn(".field public static whitelist MODEL:Ljava/lang/String;", patched_txt)
            self.assertIn(".field public static whitelist FINGERPRINT:Ljava/lang/String;", patched_txt)
            self.assertIn(".field public static final whitelist BOARD:Ljava/lang/String;", patched_txt)

            # Assemble UrPackageManagerHook.smali to DEX
            pm_dir = Path(tmp) / "pm_smali" / "com" / "ur" / "manager"
            pm_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(pm_hook, pm_dir / "UrPackageManagerHook.smali")
            if shutil.which("java"):
                out_pm_dex = Path(tmp) / "pm_hook.dex"
                p_pm = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(Path(tmp) / "pm_smali"), "-o", str(out_pm_dex), "--api", "33"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p_pm.returncode, 0, f"UrPackageManagerHook smali failed:\n{p_pm.stderr}")

        # 2. Real frameworkA17 Build.smali + Build$VERSION.smali verification + DEX compilation
        a17_build = REPO_ROOT.parent / "frameworkA17" / "framework_unpacked" / "smali_classes3" / "android" / "os" / "Build.smali"
        a17_ver = REPO_ROOT.parent / "frameworkA17" / "framework_unpacked" / "smali_classes3" / "android" / "os" / "Build$VERSION.smali"
        if not (a17_build.is_file() and a17_ver.is_file()):
            return

        with tempfile.TemporaryDirectory() as tmp:
            cls = Path(tmp) / "smali_classes3"
            dst_b = cls / "android" / "os" / "Build.smali"
            dst_v = cls / "android" / "os" / "Build$VERSION.smali"
            dst_b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a17_build, dst_b)
            shutil.copy2(a17_ver, dst_v)

            self.assertTrue(fm._patch_build_mutable_spoof_fields_wukong(str(dst_b), build_fields))
            self.assertTrue(fm._patch_build_mutable_spoof_fields_wukong(str(dst_v), ("SECURITY_PATCH",)))

            b_txt = dst_b.read_text(encoding="utf-8")
            for fname in build_fields:
                self.assertIn(f".field public static whitelist {fname}:Ljava/lang/String;", b_txt)
                self.assertNotIn(f".field public static final whitelist {fname}:Ljava/lang/String;", b_txt)
            self.assertIn(".field public static final whitelist BOARD:Ljava/lang/String;", b_txt)

            v_txt = dst_v.read_text(encoding="utf-8")
            self.assertIn(".field public static whitelist SECURITY_PATCH:Ljava/lang/String;", v_txt)
            self.assertNotIn(".field public static final whitelist SECURITY_PATCH:Ljava/lang/String;", v_txt)
            self.assertIn(".field public static final whitelist SDK_INT:I", v_txt)

            if shutil.which("java"):
                out_dex = Path(tmp) / "build_a17.dex"
                proc = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(cls), "-o", str(out_dex), "--api", "33"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 0, f"A17 Build smali failed:\n{proc.stderr}")
                self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0)

    def test_android17_joyose_midf_and_settings_timeout_smali_compile(self) -> None:
        """Verify A17 Joyose MiDFUtils helper-delegated /data/system/mcd/df writers (h & i)
        and A17 Settings KeyguardTimeoutDropDownPreference (oled -> lcd) patch cleanly
        and compile to DEX via smali.jar.
        """
        import shutil
        from src.core import apk_mods

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        self.assertTrue(smali_jar.is_file())

        a17_joyose_w = (
            REPO_ROOT.parent / "Joyose_A17_apk_src" / "smali" / "classes" / "com" / "xiaomi" / "joyose" / "utils" / "w.smali"
        )
        a17_timeout = (
            REPO_ROOT.parent / "Settings_A17_apk_src" / "smali" / "classes2" / "com" / "android" / "settings" / "KeyguardTimeoutDropDownPreference.smali"
        )

        # 1. Joyose A17 MiDFUtils (both h(Context,String,F,I)V and i(Context,String,I,I)V)
        if a17_joyose_w.is_file():
            with tempfile.TemporaryDirectory() as tmp:
                j_cls = Path(tmp) / "Joyose_apk_src" / "smali" / "classes"
                dst_w = j_cls / "com" / "xiaomi" / "joyose" / "utils" / "w.smali"
                dst_w.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a17_joyose_w, dst_w)

                patched_n = apk_mods._patch_joyose_midf_utils(str(Path(tmp) / "Joyose_apk_src"))
                self.assertEqual(patched_n, 2, "Expected both MiDFUtils writer methods h & i patched on A17")
                # Idempotent on second call
                self.assertEqual(apk_mods._patch_joyose_midf_utils(str(Path(tmp) / "Joyose_apk_src")), 0)

                w_txt = dst_w.read_text(encoding="utf-8")
                self.assertEqual(w_txt.count("ForceMaxFps;->isForceMaxFps"), 2)

                if shutil.which("java"):
                    out_j_dex = Path(tmp) / "joyose_midf_a17.dex"
                    pj = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", str(j_cls), "-o", str(out_j_dex), "--api", "33"],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(pj.returncode, 0, f"Joyose A17 MiDFUtils smali failed:\n{pj.stderr}")
                    self.assertTrue(out_j_dex.is_file() and out_j_dex.stat().st_size > 0)

        # 2. Settings A17 KeyguardTimeoutDropDownPreference (oled -> lcd)
        if a17_timeout.is_file():
            with tempfile.TemporaryDirectory() as tmp:
                s_cls = Path(tmp) / "Settings_apk_src" / "smali" / "classes2"
                dst_t = s_cls / "com" / "android" / "settings" / "KeyguardTimeoutDropDownPreference.smali"
                dst_t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(a17_timeout, dst_t)

                apk_mods._handle_screen_never_timeout(tmp, None)
                t_txt = dst_t.read_text(encoding="utf-8")
                self.assertIn('const-string/jumbo v1, "lcd"', t_txt)
                self.assertNotIn('const-string/jumbo v1, "oled"', t_txt)

                if shutil.which("java"):
                    out_s_dex = Path(tmp) / "settings_timeout_a17.dex"
                    ps = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", str(s_cls), "-o", str(out_s_dex), "--api", "33"],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(ps.returncode, 0, f"Settings A17 timeout smali failed:\n{ps.stderr}")
                    self.assertTrue(out_s_dex.is_file() and out_s_dex.stat().st_size > 0)

    def test_accessibility_manager_service_addclient_trampoline_outside_catchall(self) -> None:
        """Verify _patch_accessibility_manager_service_wukong_a15 routes addClient()
        return-wide through a trampoline placed AFTER .catchall (outside synchronized
        try/catch so ART never hits VerifyError on mLock v0), compiling cleanly on both
        K60_OS3_A15 and frameworkA17.
        """
        import re
        import shutil
        from src.core import framework_mods as fm

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        self.assertTrue(smali_jar.is_file())

        candidates = [
            (
                "K60_OS3_A15",
                REPO_ROOT.parent / "K60_OS3_A15" / "framework" / "services_unpacked" / "smali_classes"
                / "com" / "android" / "server" / "accessibility" / "AccessibilityManagerService.smali",
                "v4",
                3,
            ),
            (
                "frameworkA17",
                REPO_ROOT.parent / "frameworkA17" / "services_unpacked" / "smali_classes"
                / "com" / "android" / "server" / "accessibility" / "AccessibilityManagerService.smali",
                "v9",
                1,
            ),
        ]

        for label, src_file, exp_reg, exp_gotos in candidates:
            if not src_file.is_file():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                cls = Path(tmp) / "smali_classes"
                dst = cls / "com" / "android" / "server" / "accessibility" / "AccessibilityManagerService.smali"
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst)

                self.assertTrue(fm._patch_accessibility_manager_service_wukong_a15(str(dst)), label)
                # Idempotent on second call
                self.assertFalse(fm._patch_accessibility_manager_service_wukong_a15(str(dst)), label)

                txt = dst.read_text(encoding="utf-8")
                m = re.search(
                    r"\.method public addClient\(Landroid/view/accessibility/IAccessibilityManagerClient;I\)J.*?\.end method",
                    txt,
                    re.S,
                )
                self.assertIsNotNone(m, label)
                body = m.group(0)
                self.assertEqual(body.count(f"goto/16 :ur_a11y_ret_{exp_reg}"), exp_gotos, label)
                self.assertIn(f":ur_a11y_ret_{exp_reg}", body, label)
                # Trampoline label definition MUST appear AFTER the last .catchall directive in addClient()
                last_catch = body.rfind(".catchall")
                tramp_pos = body.find(f"\n    :ur_a11y_ret_{exp_reg}\n")
                self.assertGreater(tramp_pos, last_catch, f"{label}: trampoline must be outside .catchall")
                self.assertIn("UrHmaPolicyBridge;->maybeSpoofAccessibilityState(IJ)J", body[tramp_pos:], label)
                self.assertNotIn("UrHmaPolicyBridge;->maybeSpoofAccessibilityState", body[:tramp_pos], label)

                if shutil.which("java"):
                    out_dex = Path(tmp) / f"ams_{label}.dex"
                    proc = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", str(cls), "-o", str(out_dex), "--api", "33"],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(proc.returncode, 0, f"{label} AMS smali failed:\n{proc.stderr}")
                    self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0, label)

    def test_wukong_a14_keystore_patches_and_assembles(self) -> None:
        import shutil
        from src.core import framework_mods as fm

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        a14_fw = REPO_ROOT.parent / "frameworkA14" / "framework_unpacked" / "smali_classes3" / "android" / "security"
        with tempfile.TemporaryDirectory() as tmp:
            cls = Path(tmp) / "smali"
            sec_dir = cls / "android" / "security"
            sec_dir.mkdir(parents=True, exist_ok=True)
            ksl = sec_dir / "KeyStoreSecurityLevel.smali"
            ks2 = sec_dir / "KeyStore2.smali"
            if (a14_fw / "KeyStoreSecurityLevel.smali").is_file() and (a14_fw / "KeyStore2.smali").is_file():
                shutil.copy2(a14_fw / "KeyStoreSecurityLevel.smali", ksl)
                shutil.copy2(a14_fw / "KeyStore2.smali", ks2)
            else:
                ksl.write_text(
                    ".class public Landroid/security/KeyStoreSecurityLevel;\n"
                    ".super Ljava/lang/Object;\n"
                    ".field private final blacklist mSecurityLevel:Landroid/system/keystore2/IKeystoreSecurityLevel;\n"
                    ".method public constructor blacklist <init>(Landroid/system/keystore2/IKeystoreSecurityLevel;)V\n"
                    "    .registers 3\n"
                    "    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n"
                    "    return-void\n"
                    ".end method\n"
                    ".method public blacklist generateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[B)Landroid/system/keystore2/KeyMetadata;\n"
                    "    .registers 14\n"
                    "    new-instance v7, Landroid/security/KeyStoreSecurityLevel$$ExternalSyntheticLambda1;\n"
                    "    const/4 v0, 0x0\n"
                    "    return-object v0\n"
                    ".end method\n",
                    encoding="utf-8",
                )
                ks2.write_text(
                    ".class public Landroid/security/KeyStore2;\n"
                    ".super Ljava/lang/Object;\n"
                    ".method static synthetic blacklist lambda$getSecurityLevel$6(ILandroid/system/keystore2/IKeystoreService;)Landroid/security/KeyStoreSecurityLevel;\n"
                    "    .registers 4\n"
                    "    new-instance v0, Landroid/security/KeyStoreSecurityLevel;\n"
                    "    const/4 v1, 0x0\n"
                    "    invoke-direct {v0, v1}, Landroid/security/KeyStoreSecurityLevel;-><init>(Landroid/system/keystore2/IKeystoreSecurityLevel;)V\n"
                    "    return-object v0\n"
                    ".end method\n"
                    ".method public blacklist deleteKey(Landroid/system/keystore2/KeyDescriptor;)V\n"
                    "    .registers 3\n"
                    "    new-instance v0, Landroid/security/KeyStore2$$ExternalSyntheticLambda1;\n"
                    "    return-void\n"
                    ".end method\n"
                    ".method public blacklist getKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;\n"
                    "    .registers 3\n"
                    "    new-instance v0, Landroid/security/KeyStore2$$ExternalSyntheticLambda4;\n"
                    "    const/4 v0, 0x0\n"
                    "    return-object v0\n"
                    ".end method\n",
                    encoding="utf-8",
                )

            self.assertTrue(fm._patch_keystore_security_level_wukong_a15(str(ksl)))
            self.assertTrue(fm._patch_keystore2_wukong_a15(str(ks2)))
            self.assertIn("UrFrameworkBridge;->maybeGenerateKey", ksl.read_text(encoding="utf-8"))
            self.assertIn("UrFrameworkBridge;->deleteKey", ks2.read_text(encoding="utf-8"))
            self.assertIn("UrFrameworkBridge;->preGetKeyEntry", ks2.read_text(encoding="utf-8"))
            self.assertIn("UrFrameworkBridge;->postGetKeyEntry", ks2.read_text(encoding="utf-8"))

            if shutil.which("java") and smali_jar.is_file():
                out_dex = Path(tmp) / "ks_a14.dex"
                proc = subprocess.run(
                    ["java", "-jar", str(smali_jar), "a", str(cls), "-o", str(out_dex), "--api", "34"],
                    capture_output=True,
                    text=True,
                )
                if proc.returncode != 3221226505:
                    self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
                    self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0)

    def test_a14_systemui_notif_and_powerkeeper_thermal_manager(self) -> None:
        import shutil
        from src.core import apk_mods as am

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            # 1. SystemUI OS1/A14 paths (NotificationUtil + NotificationSettingsManager + FoldCoordinator)
            sui_cls = work / "MiuiSystemUI_apk_src" / "smali" / "classes"
            nu = sui_cls / "com/android/systemui/statusbar/notification/NotificationUtil.smali"
            nsm = sui_cls / "com/android/systemui/statusbar/notification/NotificationSettingsManager.smali"
            fc = sui_cls / "com/android/systemui/statusbar/notification/collection/coordinator/FoldCoordinator.smali"
            for p in (nu, nsm, fc):
                p.parent.mkdir(parents=True, exist_ok=True)
            a14_sui = REPO_ROOT.parent / "MiuiSystemUI_A14_apk_src" / "smali" / "classes"
            if (a14_sui / "com/android/systemui/statusbar/notification/NotificationUtil.smali").is_file():
                shutil.copy2(a14_sui / "com/android/systemui/statusbar/notification/NotificationUtil.smali", nu)
                shutil.copy2(a14_sui / "com/android/systemui/statusbar/notification/NotificationSettingsManager.smali", nsm)
                shutil.copy2(a14_sui / "com/android/systemui/statusbar/notification/collection/coordinator/FoldCoordinator.smali", fc)
            else:
                nu.write_text(
                    ".class public Lcom/android/systemui/statusbar/notification/NotificationUtil;\n"
                    ".super Ljava/lang/Object;\n"
                    ".method public static shouldSuppressFold()Z\n"
                    "    .registers 1\n"
                    "    sget-boolean v0, Lcom/miui/utils/configs/MiuiConfigs;->IS_INTERNATIONAL_BUILD:Z\n"
                    "    return v0\n"
                    ".end method\n",
                    encoding="utf-8",
                )
                nsm.write_text(
                    ".class public Lcom/android/systemui/statusbar/notification/NotificationSettingsManager;\n"
                    ".super Ljava/lang/Object;\n"
                    ".method public init()V\n"
                    "    .registers 2\n"
                    "    sget-boolean v0, Lcom/miui/utils/configs/MiuiConfigs;->IS_INTERNATIONAL_BUILD:Z\n"
                    "    return-void\n"
                    ".end method\n",
                    encoding="utf-8",
                )
                fc.write_text(
                    ".class public Lcom/android/systemui/statusbar/notification/collection/coordinator/FoldCoordinator;\n"
                    ".super Ljava/lang/Object;\n"
                    ".method public final attach(Ljava/lang/Object;)V\n"
                    "    .registers 2\n"
                    "    return-void\n"
                    ".end method\n",
                    encoding="utf-8",
                )

            am._handle_fix_notification_systemui(str(work), None)
            am._handle_fix_earlier_notification(str(work), None)
            self.assertIn("Lmiui/hyperur/Build;->IS_UR_BUILD:Z", nsm.read_text(encoding="utf-8"))
            self.assertIn("const/4 v0, 0x1", nu.read_text(encoding="utf-8"))
            self.assertTrue((sui_cls / "miui/hyperur/Build.smali").is_file())

            # 2. PowerKeeper A14 PowerKeeperApplication (field `a` + Lmiuix/app/Application;)
            pk_cls = work / "PowerKeeper_apk_src" / "smali" / "classes"
            pka = pk_cls / "com/miui/powerkeeper/PowerKeeperApplication.smali"
            pka.parent.mkdir(parents=True, exist_ok=True)
            a14_pka = REPO_ROOT.parent / "PowerKeeper_A14_apk_src/smali/classes/com/miui/powerkeeper/PowerKeeperApplication.smali"
            if a14_pka.is_file():
                shutil.copy2(a14_pka, pka)
            else:
                pka.write_text(
                    ".class public Lcom/miui/powerkeeper/PowerKeeperApplication;\n"
                    ".super Lmiuix/app/Application;\n"
                    ".field private static a:Landroid/content/Context;\n"
                    ".method public onCreate()V\n"
                    "    .locals 2\n"
                    "    invoke-super {p0}, Lmiuix/app/Application;->onCreate()V\n"
                    "    return-void\n"
                    ".end method\n",
                    encoding="utf-8",
                )

            am._handle_thermal_manager(str(work), None)
            pka_txt = pka.read_text(encoding="utf-8")
            self.assertIn(".field public static zkContext:Landroid/content/Context;", pka_txt)
            self.assertIn("sput-object p0, Lcom/miui/powerkeeper/PowerKeeperApplication;->zkContext:Landroid/content/Context;", pka_txt)
            self.assertIn("Lcom/thermalzk/ThermalHook;->init()V", pka_txt)

            if shutil.which("java") and smali_jar.is_file():
                for label, sdir in (("sui_a14", sui_cls), ("pk_a14", pk_cls)):
                    out_dex = Path(tmp) / f"{label}.dex"
                    proc = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", str(sdir), "-o", str(out_dex), "--api", "34"],
                        capture_output=True,
                        text=True,
                    )
                    if proc.returncode != 3221226505:
                        self.assertEqual(proc.returncode, 0, f"{label}:\n{proc.stderr or proc.stdout}")
                        self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0)

    def test_replace_logo_hyperur_patches_miui_version_card_in_place_a14_to_a17(self) -> None:
        """Verify _handle_replace_logo_hyperur patches @id/miui_logo_view in-place
        instead of overwriting layout/miui_version_card.xml with OS2/OS3 HyperCardView
        markup that breaks APKEditor on Android 14 (missing @style/MyCardView.Border).
        """
        import shutil
        import xml.etree.ElementTree as ET
        from src.core import apk_mods as am

        a14_fallback_xml = (
            "<?xml version='1.0' encoding='utf-8' ?>\n"
            '<RelativeLayout android:layout_width="fill_parent"\n'
            '                android:layout_height="@dimen/my_device_os_logo_area_height" xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '  <ImageView android:id="@id/miui_logo_view"\n'
            '             android:layout_width="@dimen/my_device_os_logo_width"\n'
            '             android:layout_height="@dimen/my_device_os_logo_height"\n'
            '             android:layout_marginTop="@dimen/my_device_os_logo_margin_top"\n'
            '             android:scaleType="fitXY"\n'
            '             android:layout_centerHorizontal="true"\n'
            '             android:alpha="0.0" />\n'
            '  <RelativeLayout android:id="@id/update_hint">\n'
            '    <TextView android:id="@id/update_hint_text" style="@style/Widget.Button.Primary" />\n'
            '  </RelativeLayout>\n'
            '</RelativeLayout>\n'
        )
        os3_fallback_xml = (
            "<?xml version='1.0' encoding='utf-8' ?>\n"
            '<RelativeLayout android:layout_width="fill_parent"\n'
            '                android:layout_height="@dimen/my_device_os_logo_area_height" xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '  <ImageView android:id="@id/miui_logo_view"\n'
            '             android:layout_width="@dimen/my_device_os_logo_width"\n'
            '             android:layout_height="@dimen/my_device_os_logo_height"\n'
            '             android:layout_marginTop="@dimen/my_device_os_logo_margin_top"\n'
            '             android:scaleType="fitXY"\n'
            '             android:layout_centerHorizontal="true"\n'
            '             android:alpha="0.0" />\n'
            '  <miuix.cardview.HyperCardView android:id="@id/update_hint_text" style="@style/MyCardView.Border" />\n'
            '</RelativeLayout>\n'
        )

        android_ns = "{http://schemas.android.com/apk/res/android}"
        cases = [
            ("Settings_A14_apk_src", a14_fallback_xml, "@style/Widget.Button.Primary", "@style/MyCardView.Border"),
            ("Settings_A15_apk_src", os3_fallback_xml, "@style/MyCardView.Border", None),
            ("Settings_A16_apk_src", os3_fallback_xml, "@style/MyCardView.Border", None),
            ("Settings_A17_apk_src", os3_fallback_xml, "@style/MyCardView.Border", None),
        ]

        for folder_name, fallback_xml, must_contain, must_not_contain in cases:
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                res_dir = work / "Settings_apk_src" / "resources" / "package_1" / "res"
                for sub in ("drawable", "drawable-night", "layout"):
                    (res_dir / sub).mkdir(parents=True, exist_ok=True)
                (res_dir / "drawable" / "xiaomi_os_logo.xml").write_text("<vector/>", encoding="utf-8")
                (res_dir / "drawable-night" / "xiaomi_os_logo.xml").write_text("<vector/>", encoding="utf-8")

                dst_card = res_dir / "layout" / "miui_version_card.xml"
                real_card = REPO_ROOT.parent / folder_name / "resources" / "package_1" / "res" / "layout" / "miui_version_card.xml"
                if real_card.is_file():
                    shutil.copy2(real_card, dst_card)
                else:
                    dst_card.write_text(fallback_xml, encoding="utf-8")

                am._handle_replace_logo_hyperur(str(work), None)
                patched_once = dst_card.read_text(encoding="utf-8")

                # Second run must be idempotent
                am._handle_replace_logo_hyperur(str(work), None)
                patched_twice = dst_card.read_text(encoding="utf-8")
                self.assertEqual(patched_once, patched_twice, folder_name)

                # Well-formed XML with @id/miui_logo_view resized to 300dp x 300dp and no layout_marginTop
                root = ET.fromstring(patched_once)
                logo_views = [
                    el for el in root.iter("ImageView")
                    if el.attrib.get(f"{android_ns}id") == "@id/miui_logo_view"
                ]
                self.assertEqual(len(logo_views), 1, folder_name)
                iv = logo_views[0]
                self.assertEqual(iv.attrib.get(f"{android_ns}layout_width"), "300dp", folder_name)
                self.assertEqual(iv.attrib.get(f"{android_ns}layout_height"), "300dp", folder_name)
                self.assertNotIn(f"{android_ns}layout_marginTop", iv.attrib, folder_name)

                self.assertIn(must_contain, patched_once, folder_name)
                if must_not_contain:
                    self.assertNotIn(must_not_contain, patched_once, folder_name)

                # Drawables were still replaced from bin/logo
                self.assertEqual(
                    (res_dir / "drawable" / "xiaomi_os_logo.xml").read_bytes(),
                    (REPO_ROOT / "bin" / "logo" / "drawable" / "xiaomi_os_logo.xml").read_bytes(),
                    folder_name,
                )

    def test_settings_glass_real_a15_a16_a17_smali_compile(self) -> None:
        """Verify _handle_settings_glass stages SettingsGlassHelper and hooks
        SettingsApplication, PreferenceFragment, FrameDecoration, and CardItemDecoration
        idempotently across real Settings A15, A16, and A17 sources, and assembles with smali.jar.
        """
        import shutil
        from src.core import apk_mods as am

        self.assertIn("settings_glass", am.SETTINGS_MOD_KEYS)
        self.assertIn("settings_glass", am._SETTINGS_HANDLERS)

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        cases = [
            ("Settings_15_apk_src", "classes3", "classes10", "classes11"),
            ("Settings_16_apk_src", "classes3", "classes11", "classes12"),
            ("Settings_17_apk_src", "classes2", "classes11", "classes12"),
        ]

        rel_targets = (
            ("com/android/settings/SettingsApplication.smali", "sa"),
            ("miuix/preference/PreferenceFragment.smali", "pref"),
            ("miuix/preference/PreferenceFragment$FrameDecoration.smali", "pref"),
            ("miuix/recyclerview/card/CardItemDecoration.smali", "pref"),
        )

        tested = 0
        for folder_name, sa_cls, pref_cls, top_cls in cases:
            real_root = REPO_ROOT.parent / folder_name
            if not real_root.is_dir():
                continue
            tested += 1
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                s_src = work / "Settings_apk_src"
                (s_src / "smali" / top_cls).mkdir(parents=True, exist_ok=True)
                copied: list[Path] = []
                for rel, kind in rel_targets:
                    cls_name = sa_cls if kind == "sa" else pref_cls
                    src_f = real_root / "smali" / cls_name / rel
                    self.assertTrue(src_f.is_file(), f"Missing {src_f}")
                    dst_f = s_src / "smali" / cls_name / rel
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                    copied.append(dst_f)

                am._handle_settings_glass(str(work), None)
                pass1 = {p: p.read_text(encoding="utf-8") for p in copied}

                # Second run must be a complete no-op (idempotent)
                am._handle_settings_glass(str(work), None)
                pass2 = {p: p.read_text(encoding="utf-8") for p in copied}
                self.assertEqual(pass1, pass2, folder_name)

                # Helper smali staged into highest classes* dir
                helper_dir = s_src / "smali" / top_cls / "com/android/settings"
                for hname in ("SettingsGlassHelper.smali", "SettingsGlassHelper$1.smali", "SettingsGlassHelper$2.smali"):
                    self.assertTrue((helper_dir / hname).is_file(), f"{folder_name}: missing {hname}")

                # Verify all 4 hooks
                self.assertIn("Lcom/android/settings/SettingsGlassHelper;->init(Landroid/app/Application;)V", pass1[copied[0]], folder_name)
                self.assertIn("Lcom/android/settings/SettingsGlassHelper;->isEnabled()Z", pass1[copied[1]], folder_name)
                self.assertIn("Lcom/android/settings/SettingsGlassHelper;->applyToActivity(Landroid/app/Activity;)V", pass1[copied[1]], folder_name)
                self.assertEqual(pass1[copied[2]].count("Lcom/android/settings/SettingsGlassHelper;->adjustCardColor(I)I"), 2, folder_name)
                self.assertEqual(pass1[copied[3]].count("Lcom/android/settings/SettingsGlassHelper;->adjustCardColor(I)I"), 1, folder_name)

                # Assemble all modified + staged smali files together into a real DEX
                if shutil.which("java") and smali_jar.is_file():
                    stage = Path(tmp) / "dex_stage"
                    stage.mkdir()
                    for p in copied:
                        shutil.copy2(p, stage / p.name)
                    for hname in ("SettingsGlassHelper.smali", "SettingsGlassHelper$1.smali", "SettingsGlassHelper$2.smali"):
                        shutil.copy2(helper_dir / hname, stage / hname)
                    out_dex = Path(tmp) / f"{folder_name}_glass.dex"
                    proc = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", str(stage), "-o", str(out_dex), "--api", "35"],
                        capture_output=True,
                        text=True,
                    )
                    if proc.returncode != 3221226505:
                        self.assertEqual(proc.returncode, 0, f"{folder_name}:\n{proc.stderr or proc.stdout}")
                        self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0, folder_name)

        self.assertGreaterEqual(tested, 1, "Expected at least one real Settings_*_apk_src directory")

    def test_dual_signal_real_a16_a17_and_a15_safe_skip(self) -> None:
        """Verify _handle_dual_signal patches real MiuiSystemUI A16 & A17 idempotently,
        assembles to DEX via smali.jar, and safely skips unsupported A15 layout without
        modifying any files.
        """
        import shutil
        from src.core import apk_mods as am

        self.assertIn("dual_signal", am.SYSTEMUI_MOD_KEYS)
        self.assertIn("dual_signal", am._SYSTEMUI_HANDLERS)

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        target_rels = (
            "com/android/systemui/statusbar/connectivity/MobileSignalController.smali",
            "com/android/systemui/statusbar/connectivity/NetworkControllerImpl.smali",
            "com/android/systemui/statusbar/pipeline/mobile/ui/binder/MiuiMobileIconBinder.smali",
            "com/android/systemui/statusbar/pipeline/mobile/ui/binder/MiuiMobileIconBinder$bind$1$1$1$1.smali",
            "com/android/systemui/statusbar/pipeline/shared/ui/view/ModernStatusBarView.smali",
        )

        # 1. A16 & A17 must patch cleanly and assemble to DEX
        for folder_name in ("MiuiSystemUI_16_apk_src", "MiuiSystemUI_17_apk_src"):
            real_root = REPO_ROOT.parent / folder_name
            if not real_root.is_dir():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                s_src = work / "MiuiSystemUI_apk_src"
                (s_src / "smali" / "classes").mkdir(parents=True, exist_ok=True)
                (s_src / "smali" / "classes3").mkdir(parents=True, exist_ok=True)
                copied: list[Path] = []
                for rel in target_rels:
                    hits = [p for p in (real_root / "smali").glob(f"*/{rel}") if p.is_file()]
                    self.assertEqual(len(hits), 1, f"{folder_name}: {rel}")
                    dst = s_src / hits[0].relative_to(real_root)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(hits[0], dst)
                    copied.append(dst)

                am._handle_dual_signal(str(work), None)
                pass1 = {p: p.read_text(encoding="utf-8") for p in copied}
                # Second run must be idempotent
                am._handle_dual_signal(str(work), None)
                pass2 = {p: p.read_text(encoding="utf-8") for p in copied}
                self.assertEqual(pass1, pass2, folder_name)

                helper_dir = s_src / "smali" / "classes4" / "com/mod/dualsignal"
                self.assertTrue((helper_dir / "DualSignal.smali").is_file(), folder_name)
                for p in copied:
                    self.assertIn("Lcom/mod/dualsignal/DualSignal;", pass1[p], f"{folder_name}: {p.name}")

                if shutil.which("java") and smali_jar.is_file():
                    stage = Path(tmp) / "dex_stage"
                    stage.mkdir()
                    for p in copied:
                        shutil.copy2(p, stage / p.name)
                    for hf in helper_dir.glob("*.smali"):
                        shutil.copy2(hf, stage / hf.name)
                    out_dex = Path(tmp) / f"{folder_name}_ds.dex"
                    proc = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", str(stage), "-o", str(out_dex), "--api", "35"],
                        capture_output=True,
                        text=True,
                    )
                    if proc.returncode != 3221226505:
                        self.assertEqual(proc.returncode, 0, f"{folder_name}:\n{proc.stderr or proc.stdout}")
                        self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0, folder_name)

        # 2. A15 unsupported signature must skip safely with zero file modifications
        a15_root = REPO_ROOT.parent / "MiuiSystemUI_15_apk_src"
        if a15_root.is_dir():
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                s_src = work / "MiuiSystemUI_apk_src"
                (s_src / "smali" / "classes").mkdir(parents=True, exist_ok=True)
                copied_a15: list[Path] = []
                for rel in target_rels:
                    hits = [p for p in (a15_root / "smali").glob(f"*/{rel}") if p.is_file()]
                    self.assertEqual(len(hits), 1, f"A15: {rel}")
                    dst = s_src / hits[0].relative_to(a15_root)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(hits[0], dst)
                    copied_a15.append(dst)
                before = {p: p.read_bytes() for p in copied_a15}
                am._handle_dual_signal(str(work), None)
                after = {p: p.read_bytes() for p in copied_a15}
                self.assertEqual(before, after)
                self.assertFalse(list(s_src.rglob("DualSignal.smali")))

    def test_provision_replace_logo_hyperur_a15_a16_a17(self) -> None:
        """Verify _handle_replace_logo_provision handles A15 (white), A16 (dark),
        and A17 (GPU glass main_logo.png + main_logo_udf.png + fallback vectors)
        idempotently with valid XML output.
        """
        import xml.etree.ElementTree as ET
        from src.core import apk_mods as am

        self.assertIn("replace_logo_hyperur", am.PROVISION_MOD_KEYS)
        self.assertEqual(am._PROVISION_HANDLERS["replace_logo_hyperur"], "_handle_replace_logo_provision")

        src_png = REPO_ROOT / "bin" / "provision_logo" / "main_logo.png"
        src_udf = REPO_ROOT / "bin" / "provision_logo" / "main_logo_udf.png"
        self.assertTrue(src_png.is_file() and src_png.stat().st_size > 1000)
        self.assertTrue(src_udf.is_file() and src_udf.stat().st_size > 1000)

        # 1. A15 (white new_logo_image) + A16 (dark new_logo_image)
        for label, orig_fill, expected_fill in (
            ("A15", "#ffffff", "#FFFFFFFF"),
            ("A16", "#242424", "#FF242424"),
        ):
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                res = work / "Provision_apk_src" / "resources" / "package_1" / "res"
                (res / "drawable").mkdir(parents=True)
                (res / "values").mkdir(parents=True)
                (res / "layout").mkdir(parents=True)

                (res / "drawable" / "new_logo_image.xml").write_text(
                    f'<vector android:width="321dp" android:height="46dp" xmlns:android="http://schemas.android.com/apk/res/android">'
                    f'<path android:fillColor="{orig_fill}" android:pathData="M0,0Z"/></vector>\n',
                    encoding="utf-8",
                )
                (res / "drawable" / "new_logo_image_lite.xml").write_text("<vector/>\n", encoding="utf-8")
                (res / "drawable" / "logo_image.xml").write_text("<vector/>\n", encoding="utf-8")
                (res / "values" / "dimens.xml").write_text(
                    '<resources>'
                    '<dimen name="startup_logo_width_thirteen">320.0dp</dimen>'
                    '<dimen name="startup_logo_height_thirteen">45.28dp</dimen>'
                    '<dimen name="startup_logo_width_thirteen_flip">197.12dp</dimen>'
                    '<dimen name="startup_logo_height_thirteen_flip">31.32dp</dimen>'
                    '</resources>\n',
                    encoding="utf-8",
                )
                (res / "layout" / "startup_layout_new.xml").write_text(
                    '<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android">'
                    '<RelativeLayout android:layout_weight="40.0"/>'
                    '<RelativeLayout android:layout_weight="40.0"/>'
                    '<Space android:layout_weight="20.0"/>'
                    '</LinearLayout>\n',
                    encoding="utf-8",
                )
                (res / "layout" / "complete_layout.xml").write_text(
                    '<ConstraintLayout xmlns:android="http://schemas.android.com/apk/res/android" '
                    'xmlns:app="http://schemas.android.com/apk/res-auto">'
                    '<View android:id="@id/space_top" app:layout_constraintHeight_percent="0.4"/>'
                    '</ConstraintLayout>\n',
                    encoding="utf-8",
                )

                am._handle_replace_logo_provision(str(work), None)
                snap1 = {p: p.read_bytes() for p in res.rglob("*") if p.is_file()}
                am._handle_replace_logo_provision(str(work), None)
                snap2 = {p: p.read_bytes() for p in res.rglob("*") if p.is_file()}
                self.assertEqual(snap1, snap2, f"{label} must be idempotent")

                logo_txt = (res / "drawable" / "new_logo_image.xml").read_text(encoding="utf-8")
                self.assertIn(f'android:fillColor="{expected_fill}"', logo_txt, label)
                self.assertIn('android:viewportWidth="1095.0"', logo_txt, label)
                dim_txt = (res / "values" / "dimens.xml").read_text(encoding="utf-8")
                self.assertIn(">260.0dp<", dim_txt, label)
                self.assertIn(">140.0dp<", dim_txt, label)
                sl_txt = (res / "layout" / "startup_layout_new.xml").read_text(encoding="utf-8")
                self.assertIn('android:layout_weight="24.0"', sl_txt, label)
                self.assertIn('android:layout_weight="56.0"', sl_txt, label)
                cl_txt = (res / "layout" / "complete_layout.xml").read_text(encoding="utf-8")
                self.assertIn('app:layout_constraintHeight_percent="0.24"', cl_txt, label)
                for xp in res.rglob("*.xml"):
                    ET.parse(xp)

        # 2. A17 (main_logo.png + main_logo_udf.png + fallback vectors + sub_screen_layout)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            res = work / "Provision_apk_src" / "resources" / "package_1" / "res"
            for sub in ("drawable", "drawable-nodpi", "drawable-sw600dp-xhdpi", "values", "layout"):
                (res / sub).mkdir(parents=True)

            (res / "drawable-nodpi" / "main_logo.png").write_bytes(b"old-logo")
            (res / "drawable-nodpi" / "main_logo_udf.png").write_bytes(b"old-udf")
            for rel in (
                "drawable/provision_os_logo.xml",
                "drawable/logo_image_end.xml",
                "drawable-sw600dp-xhdpi/logo_image_end.xml",
                "drawable/logo_image_startup.xml",
                "drawable/logo_image.xml",
                "drawable/ic_sub_image.xml",
            ):
                (res / rel).write_text("<vector/>\n", encoding="utf-8")
            (res / "values" / "dimens.xml").write_text(
                '<resources>'
                '<dimen name="congratulation_logo_width">330.0dp</dimen>'
                '<dimen name="congratulation_logo_height">47.0dp</dimen>'
                '<dimen name="congratulation_logo_center_offset">-23.5dp</dimen>'
                '</resources>\n',
                encoding="utf-8",
            )
            (res / "layout" / "sub_screen_layout.xml").write_text(
                '<ConstraintLayout xmlns:android="http://schemas.android.com/apk/res/android">'
                '<ImageView android:id="@id/logo_image"\n'
                '           android:layout_width="143.0dp"\n'
                '           android:layout_height="23.0dp" />'
                '</ConstraintLayout>\n',
                encoding="utf-8",
            )

            am._handle_replace_logo_provision(str(work), None)
            self.assertEqual((res / "drawable-nodpi" / "main_logo.png").read_bytes(), src_png.read_bytes())
            self.assertEqual((res / "drawable-nodpi" / "main_logo_udf.png").read_bytes(), src_udf.read_bytes())
            self.assertIn("#FFFFFFFF", (res / "drawable" / "provision_os_logo.xml").read_text(encoding="utf-8"))
            self.assertIn("#FFFFFFFF", (res / "drawable" / "logo_image_end.xml").read_text(encoding="utf-8"))
            self.assertIn("#FF242424", (res / "drawable" / "logo_image_startup.xml").read_text(encoding="utf-8"))
            dim_txt = (res / "values" / "dimens.xml").read_text(encoding="utf-8")
            self.assertIn(">265.0dp<", dim_txt)
            self.assertIn(">246.0dp<", dim_txt)
            self.assertIn(">-123.0dp<", dim_txt)
            sub_txt = (res / "layout" / "sub_screen_layout.xml").read_text(encoding="utf-8")
            self.assertIn('android:layout_width="120.0dp"', sub_txt)
            self.assertIn('android:layout_height="120.0dp"', sub_txt)
            for xp in res.rglob("*.xml"):
                ET.parse(xp)

    def test_contacts_and_mms_glass_discovery_and_real_a15_a16_a17_smali_compile(self) -> None:
        """Verify MIUIContactsT (product/priv-app/MIUIContactsT/MIUIContactsT.apk) and
        MiuiMms (product/priv-app/MiuiMms/MiuiMms.apk) discovery, safe skip when absent,
        mod_overrides allowlist, and real A15/A16/A17 smali patching + smali.jar DEX assembly.
        """
        import shutil
        from scripts.apply_mod_overrides import parse_overrides
        from src.core import apk_mods as am

        # 1. Allowlist + handler registry checks
        valid, ignored = parse_overrides(
            "enable_contacts_mods=true,enable_mms_mods=false,contacts_glass=true,mms_glass=false"
        )
        self.assertEqual(ignored, [])
        self.assertEqual(
            valid,
            {
                "enable_contacts_mods": "true",
                "enable_mms_mods": "false",
                "contacts_glass": "true",
                "mms_glass": "false",
            },
        )
        self.assertIn("contacts_glass", am.CONTACTS_MOD_KEYS)
        self.assertIn("mms_glass", am.MMS_MOD_KEYS)

        # 2. APK path discovery + safe skip when absent
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "Source"
            src.mkdir()
            self.assertIsNone(am._find_contacts_apk(str(src)))
            self.assertIsNone(am._find_mms_apk(str(src)))
            applied = am.run_apk_mods(src, {"contacts": ["contacts_glass"], "mms": ["mms_glass"]})
            self.assertEqual(applied, {})

            c_apk = src / "product" / "priv-app" / "MIUIContactsT" / "MIUIContactsT.apk"
            m_apk = src / "product" / "priv-app" / "MiuiMms" / "MiuiMms.apk"
            c_apk.parent.mkdir(parents=True)
            m_apk.parent.mkdir(parents=True)
            c_apk.write_bytes(b"PK")
            m_apk.write_bytes(b"PK")
            self.assertEqual(am._find_contacts_apk(str(src)), str(c_apk))
            self.assertEqual(am._find_mms_apk(str(src)), str(m_apk))

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"

        def _assemble_stage(stage_dir: Path, out_dex: Path, label: str) -> None:
            if not (shutil.which("java") and smali_jar.is_file()):
                return
            proc = subprocess.run(
                ["java", "-jar", str(smali_jar), "a", str(stage_dir), "-o", str(out_dex), "--api", "35"],
                capture_output=True,
                text=True,
            )
            if proc.returncode != 3221226505:
                self.assertEqual(proc.returncode, 0, f"{label}:\n{proc.stderr or proc.stdout}")
                self.assertTrue(out_dex.is_file() and out_dex.stat().st_size > 0, label)

        # 3. Real Contacts A15 / A16 / A17 (unobfuscated A15/A16 + R8 A17)
        contacts_cases = [
            (
                "MIUIContactsT_15_apk_src",
                "classes3",
                [
                    ("classes", "com/android/contacts/ContactsApplication.smali"),
                    ("classes2", "miuix/appcompat/internal/app/widget/ActionBarContainer.smali"),
                    ("classes2", "miuix/navigator/bottomnavigation/BottomNavigationView.smali"),
                    ("classes3", "miuix/preference/PreferenceFragment$FrameDecoration.smali"),
                    ("classes3", "miuix/recyclerview/card/CardItemDecoration.smali"),
                    ("classes3", "miuix/recyclerview/card/base/BaseDecoration.smali"),
                ],
                5,
                1,
            ),
            (
                "MIUIContactsT_17_apk_src",
                "classes4",
                [
                    ("classes", "com/android/contacts/ContactsApplication.smali"),
                    ("classes", "com/android/contacts/preference/DisplayOptionsPreferenceFragment.smali"),
                    ("classes2", "miuix/appcompat/internal/app/widget/ActionBarContainer.smali"),
                    ("classes3", "miuix/navigator/bottomnavigation/BottomNavigationView.smali"),
                    ("classes3", "miuix/preference/u.smali"),
                    ("classes3", "miuix/preference/u$e.smali"),
                    ("classes3", "g9/a.smali"),
                    ("classes3", "f9/f.smali"),
                ],
                6,
                1,
            ),
        ]

        for folder, top_cls, files, exp_fd_sets, exp_cid_sets in contacts_cases:
            real_root = REPO_ROOT.parent / folder
            if not real_root.is_dir():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                c_src = work / "MIUIContactsT_apk_src"
                (c_src / "smali" / top_cls).mkdir(parents=True, exist_ok=True)
                shutil.copy2(real_root / "AndroidManifest.xml", c_src / "AndroidManifest.xml")
                copied: list[tuple[str, Path]] = []
                for cls_dir, rel in files:
                    src_f = real_root / "smali" / cls_dir / rel
                    self.assertTrue(src_f.is_file(), f"Missing {src_f}")
                    dst_f = c_src / "smali" / cls_dir / rel
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                    copied.append((rel, dst_f))

                am._handle_contacts_glass(str(work), None)
                pass1 = {rel: p.read_text(encoding="utf-8") for rel, p in copied}
                am._handle_contacts_glass(str(work), None)
                pass2 = {rel: p.read_text(encoding="utf-8") for rel, p in copied}
                self.assertEqual(pass1, pass2, f"{folder} not idempotent")

                self.assertIn("Lcom/android/contacts/ContactsGlassHelper;->init(Landroid/app/Application;)V", pass1["com/android/contacts/ContactsApplication.smali"], folder)
                self.assertIn("Lcom/android/contacts/ContactsGlassHelper;->isEnabled()Z", pass1["miuix/appcompat/internal/app/widget/ActionBarContainer.smali"], folder)
                self.assertEqual(pass1["miuix/navigator/bottomnavigation/BottomNavigationView.smali"].count("Lcom/android/contacts/ContactsGlassHelper;->isEnabled()Z"), 3, folder)

                fd_rel = [r for r, _ in copied if "FrameDecoration" in r or r.endswith("u$e.smali")][0]
                cid_rel = [r for r, _ in copied if "CardItemDecoration" in r or r.endswith("f9/f.smali")][0]
                base_rel = [r for r, _ in copied if "BaseDecoration" in r or r.endswith("g9/a.smali")][0]
                self.assertEqual(pass1[fd_rel].count("Lcom/android/contacts/ContactsGlassHelper;->adjustCardColor(I)I"), exp_fd_sets, folder)
                self.assertEqual(pass1[cid_rel].count("Lcom/android/contacts/ContactsGlassHelper;->adjustCardColor(I)I"), exp_cid_sets, folder)
                self.assertIn("Lcom/android/contacts/ContactsGlassHelper;->getLayerCardAlpha()I", pass1[base_rel], folder)

                stage = work / "dex_stage"
                for rel, p in copied:
                    dst = stage / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dst)
                helper_dir = c_src / "smali" / top_cls / "com/android/contacts"
                self.assertIn("hyperur_contacts_mms_glass_enabled", (helper_dir / "ContactsGlassHelper.smali").read_text(encoding="utf-8"), folder)
                for hname in ("ContactsGlassHelper.smali", "ContactsGlassHelper$1.smali", "ContactsGlassHelper$2.smali", "ContactsGlassHelper$3.smali", "ContactsGlassHelper$4.smali"):
                    self.assertTrue((helper_dir / hname).is_file(), f"{folder}: missing {hname}")
                    dst = stage / "com/android/contacts" / hname
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(helper_dir / hname, dst)
                _assemble_stage(stage, work / f"{folder}.dex", folder)

        # 4. Real Mms A15 / A17 (R8-obfuscated PreferenceFragment + FrameDecoration + BaseDecoration)
        mms_cases = [
            (
                "MiuiMms_15_apk_src",
                "classes2",
                [
                    ("classes", "com/android/mms/MmsApp.smali"),
                    ("classes", "com/android/mms/ui/MessagingPreferenceActivity.smali"),
                    ("classes", "com/android/mms/ui/MessagingPreferenceActivity$b.smali"),
                    ("classes", "sn/m.smali"),
                    ("classes", "sn/m$a.smali"),
                    ("classes", "un/a.smali"),
                    ("classes", "miuix/appcompat/internal/app/widget/ActionBarContainer.smali"),
                ],
                "sn/m$a.smali",
                "un/a.smali",
                6,
            ),
            (
                "MiuiMms_17_apk_src",
                "classes2",
                [
                    ("classes", "com/android/mms/MmsApp.smali"),
                    ("classes", "com/android/mms/ui/MessagingPreferenceActivity.smali"),
                    ("classes", "com/android/mms/ui/MessagingPreferenceActivity$a.smali"),
                    ("classes2", "un/p.smali"),
                    ("classes2", "un/p$c.smali"),
                    ("classes2", "yn/a.smali"),
                    ("classes", "miuix/appcompat/internal/app/widget/ActionBarContainer.smali"),
                ],
                "un/p$c.smali",
                "yn/a.smali",
                6,
            ),
        ]

        for folder, top_cls, files, fd_rel, base_rel, exp_fd_sets in mms_cases:
            real_root = REPO_ROOT.parent / folder
            if not real_root.is_dir():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                m_src = work / "MiuiMms_apk_src"
                (m_src / "smali" / top_cls).mkdir(parents=True, exist_ok=True)
                shutil.copy2(real_root / "AndroidManifest.xml", m_src / "AndroidManifest.xml")
                copied = []
                for cls_dir, rel in files:
                    src_f = real_root / "smali" / cls_dir / rel
                    self.assertTrue(src_f.is_file(), f"Missing {src_f}")
                    dst_f = m_src / "smali" / cls_dir / rel
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                    copied.append((rel, dst_f))

                am._handle_mms_glass(str(work), None)
                pass1 = {rel: p.read_text(encoding="utf-8") for rel, p in copied}
                am._handle_mms_glass(str(work), None)
                pass2 = {rel: p.read_text(encoding="utf-8") for rel, p in copied}
                self.assertEqual(pass1, pass2, f"{folder} not idempotent")

                self.assertIn("Lcom/android/mms/MmsGlassHelper;->init(Landroid/app/Application;)V", pass1["com/android/mms/MmsApp.smali"], folder)
                self.assertIn("Lcom/android/mms/MmsGlassHelper;->isEnabled()Z", pass1["miuix/appcompat/internal/app/widget/ActionBarContainer.smali"], folder)
                self.assertEqual(pass1[fd_rel].count("Lcom/android/mms/MmsGlassHelper;->adjustCardColor(I)I"), exp_fd_sets, folder)
                self.assertIn("Lcom/android/mms/MmsGlassHelper;->getLayerCardAlpha()I", pass1[base_rel], folder)

                stage = work / "dex_stage"
                for rel, p in copied:
                    dst = stage / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, dst)
                helper_dir = m_src / "smali" / top_cls / "com/android/mms"
                self.assertIn("hyperur_contacts_mms_glass_enabled", (helper_dir / "MmsGlassHelper.smali").read_text(encoding="utf-8"), folder)
                for hname in ("MmsGlassHelper.smali", "MmsGlassHelper$1.smali", "MmsGlassHelper$2.smali", "MmsGlassHelper$3.smali", "MmsGlassHelper$4.smali"):
                    self.assertTrue((helper_dir / hname).is_file(), f"{folder}: missing {hname}")
                    dst = stage / "com/android/mms" / hname
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(helper_dir / hname, dst)
                _assemble_stage(stage, work / f"{folder}.dex", folder)

    def test_apkeditor_build_dex_64k_overflow_triggers_redivision_and_clears_cache(self) -> None:
        """Verify _run_apkeditor_build_with_redivision runs redivision.jar on APKEDITOR
        unpacked dir, deletes stale .cache/, and retries APKEditor build on 64K overflow.
        """
        import shutil
        from unittest import mock
        from src.core import apk_mods as am

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            apk_src = work / "MiuiMms_apk_src"
            smali_pkg = apk_src / "smali" / "classes" / "com" / "android" / "mms"
            smali_pkg.mkdir(parents=True)
            shutil.copy2(
                REPO_ROOT / "bin" / "mms_glass" / "smali" / "com" / "android" / "mms" / "MmsGlassHelper.smali",
                smali_pkg / "MmsGlassHelper.smali",
            )
            cache_dir = apk_src / ".cache"
            cache_dir.mkdir()
            (cache_dir / "classes2.dex").write_bytes(b"stale")
            out_apk = work / "MiuiMms.apk"
            out_apk.write_bytes(b"partial")

            real_run = subprocess.run
            calls: list[list[str]] = []

            def fake_run(cmd, *args, **kwargs):
                calls.append(list(cmd))
                if "redivision.jar" in " ".join(cmd):
                    if shutil.which("java"):
                        res = real_run(cmd, *args, **kwargs)
                        if res.returncode != 3221226505:
                            return res
                    return subprocess.CompletedProcess(cmd, 0, stdout="redivided ok", stderr="")
                # First APKEditor build fails with 64K overflow; retry succeeds
                build_attempt = sum(1 for c in calls if "APKEditor.jar" in " ".join(c))
                if build_attempt == 1:
                    return subprocess.CompletedProcess(
                        cmd,
                        1,
                        stdout="",
                        stderr="Caused by: org.jf.util.ExceptionWithContext: Unsigned short value out of range: 65538",
                    )
                # On retry, stale .cache and partial APK must already be gone
                self.assertFalse(cache_dir.exists(), ".cache must be cleared before retry")
                self.assertFalse(out_apk.exists(), "partial output APK must be removed before retry")
                out_apk.write_bytes(b"PK-ok")
                return subprocess.CompletedProcess(cmd, 0, stdout="built ok", stderr="")

            with mock.patch.object(am.subprocess, "run", side_effect=fake_run):
                res = am._run_apkeditor_build_with_redivision(
                    ["java", "-jar", "APKEditor.jar", "b", "-i", str(apk_src), "-o", str(out_apk)],
                    "MiuiMms.apk",
                    str(apk_src),
                    str(out_apk),
                    str(work),
                )

            self.assertEqual(res.returncode, 0)
            self.assertEqual(len(calls), 3)
            self.assertIn("redivision.jar", " ".join(calls[1]))
            self.assertEqual(calls[1][-2:], [str(apk_src), "55000"])
            self.assertTrue(out_apk.is_file())

    def test_cc_header_info_real_a15_a17_and_a14_safe_skip(self) -> None:
        """Verify _handle_cc_header_info patches real MiuiSystemUI A15 & A17 idempotently,
        assembles cleanly with smali.jar (API 35), and safely skips unsupported layouts (A14).
        """
        import shutil
        from src.core import apk_mods as am
        from scripts import apply_mod_overrides as amo

        self.assertIn("cc_header_info", am.SYSTEMUI_MOD_KEYS)
        self.assertIn("cc_header_info", am.ALL_APK_MOD_KEYS)
        self.assertIn("cc_header_info", am._SYSTEMUI_HANDLERS)
        self.assertIn("cc_header_info", amo.ALLOWED_MOD_KEYS)

        cfg_text = (REPO_ROOT / "config.env").read_text(encoding="utf-8")
        self.assertIn("cc_header_info=true", cfg_text)

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        shade_rel = Path("com/android/systemui/controlcenter/shade")
        targets = (
            "ControlCenterHeaderView.smali",
            "ControlCenterHeaderController.smali",
            "ControlCenterHeaderExpandController$controlCenterCallback$1.smali",
            "CombinedHeaderController$start$2$1$1.smali",
        )

        for folder in ("MiuiSystemUI_15_apk_src", "MiuiSystemUI_17_apk_src"):
            real_root = REPO_ROOT.parent / folder
            if not real_root.is_dir():
                continue
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                s_src = work / "MiuiSystemUI_apk_src"
                for cls_name in ("classes", "classes2", "classes3"):
                    (s_src / "smali" / cls_name).mkdir(parents=True, exist_ok=True)
                copied = {}
                for fn in targets:
                    src_f = real_root / "smali" / "classes" / shade_rel / fn
                    self.assertTrue(src_f.is_file(), f"Missing {src_f}")
                    dst_f = s_src / "smali" / "classes" / shade_rel / fn
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                    copied[fn] = dst_f

                am._handle_cc_header_info(str(work), None)
                pass1 = {fn: p.read_text(encoding="utf-8") for fn, p in copied.items()}
                # Verify idempotency
                am._handle_cc_header_info(str(work), None)
                pass2 = {fn: p.read_text(encoding="utf-8") for fn, p in copied.items()}
                self.assertEqual(pass1, pass2, f"{folder} not idempotent")

                helper_dir = s_src / "smali" / "classes4" / shade_rel
                self.assertTrue((helper_dir / "ControlCenterHeaderInfoHelper.smali").is_file(), folder)
                self.assertTrue((helper_dir / "ControlCenterHeaderInfoHelper$RefreshRunnable.smali").is_file(), folder)

                self.assertEqual(
                    pass1["ControlCenterHeaderController.smali"].count("ControlCenterHeaderInfoHelper;->configureConstraintSet("),
                    3,
                    folder,
                )
                self.assertEqual(
                    pass1["ControlCenterHeaderController.smali"].count("ControlCenterHeaderInfoHelper;->syncAlphaFromChild("),
                    2,
                    folder,
                )
                self.assertEqual(
                    pass1["ControlCenterHeaderExpandController$controlCenterCallback$1.smali"].count(
                        "ControlCenterHeaderInfoHelper;->onAppearanceChangedForController("
                    ),
                    1,
                    folder,
                )
                self.assertEqual(
                    pass1["ControlCenterHeaderExpandController$controlCenterCallback$1.smali"].count(
                        "ControlCenterHeaderInfoHelper;->syncTranslationYFromChild("
                    ),
                    1,
                    folder,
                )
                self.assertEqual(
                    pass1["CombinedHeaderController$start$2$1$1.smali"].count("ControlCenterHeaderInfoHelper;->onHeaderAlpha("),
                    1,
                    folder,
                )
                self.assertIn("ControlCenterHeaderInfoHelper;->onVisibilityChanged(", pass1["ControlCenterHeaderView.smali"], folder)
                self.assertIn("ControlCenterHeaderInfoHelper;->onDetached(", pass1["ControlCenterHeaderView.smali"], folder)

                # Assemble all patched + helper smali files via smali.jar (when JVM runs cleanly)
                if smali_jar.is_file() and shutil.which("java"):
                    stage = work / "dex_stage"
                    stage_pkg = stage / shade_rel
                    stage_pkg.mkdir(parents=True, exist_ok=True)
                    for fn, p in copied.items():
                        shutil.copy2(p, stage_pkg / fn)
                    for fn in ("ControlCenterHeaderInfoHelper.smali", "ControlCenterHeaderInfoHelper$RefreshRunnable.smali"):
                        shutil.copy2(helper_dir / fn, stage_pkg / fn)
                    res = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", "--api", "35", str(stage), "-o", str(work / f"{folder}.dex")],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if res.returncode != 3221226505:
                        self.assertEqual(res.returncode, 0, f"{folder} smali assemble failed: {res.stderr}\n{res.stdout}")

        # Safe skip on unsupported older layout (missing ControlCenterHeaderController)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "MiuiSystemUI_apk_src" / "smali" / "classes").mkdir(parents=True)
            am._handle_cc_header_info(str(work), None)
            self.assertFalse((work / "MiuiSystemUI_apk_src" / "smali" / "classes4").exists())

    def test_systemui_plugin_mods_real_a17_a16_and_a15(self) -> None:
        import shutil
        from src.core import apk_mods as am
        from scripts import apply_mod_overrides as amo

        for k in ("plugin_slider_percent", "plugin_liquid_glass", "plugin_media_blur"):
            self.assertIn(k, am.PLUGIN_MOD_KEYS)
            self.assertIn(k, am.ALL_APK_MOD_KEYS)
            self.assertIn(k, am._PLUGIN_HANDLERS)
            self.assertIn(k, amo.ALLOWED_MOD_KEYS)
        self.assertIn("enable_plugin_mods", amo.ALLOWED_MOD_KEYS)

        cfg_text = (REPO_ROOT / "config.env").read_text(encoding="utf-8")
        for flag in (
            "enable_plugin_mods=true",
            "plugin_slider_percent=true",
            "plugin_liquid_glass=true",
            "plugin_media_blur=true",
        ):
            self.assertIn(flag, cfg_text)

        # Verify APK locator & graceful skip when absent
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "Source"
            source.mkdir(parents=True, exist_ok=True)
            self.assertIsNone(am._find_systemui_plugin_apk(str(source)))
            applied = am.run_apk_mods(source, {"plugin": list(am.PLUGIN_MOD_KEYS)})
            self.assertEqual(applied, {})

            apk_path = source / "product" / "app" / "MIUISystemUIPlugin" / "MIUISystemUIPlugin.apk"
            apk_path.parent.mkdir(parents=True, exist_ok=True)
            apk_path.write_bytes(b"PK\x03\x04")
            self.assertEqual(Path(am._find_systemui_plugin_apk(str(source))), apk_path)

        smali_jar = REPO_ROOT / "bin" / "apktool" / "smali.jar"
        dimens_rels = (
            "values/dimens.xml",
            "values-sw340dp/dimens.xml",
            "values-sw304dp/dimens.xml",
        )
        a17_targets = (
            "com/android/systemui/miui/volume/widget/VolumeBlurFrameLayout.smali",
            "com/android/systemui/miui/volume/MiuiVolumeSeekBarProgressView.smali",
            "miui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder.smali",
            "miui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder$1$1.smali",
            "miui/systemui/controlcenter/panel/main/recyclerview/MainPanelItemViewHolder.smali",
            "miui/systemui/controlcenter/panel/main/devicecenter/entry/DeviceCenterEntryViewHolder.smali",
            "miui/systemui/controlcenter/panel/main/devicecontrol/DeviceControlsEntryController$DeviceControlEntryViewHolder.smali",
            "miui/systemui/controlcenter/panel/main/media/MediaPlayerController$MediaPlayerViewHolder.smali",
            "miui/systemui/controlcenter/panel/main/media/MediaPlayerController$MediaPlayerViewHolder$updateMetaData$1$1.smali",
            "miui/systemui/controlcenter/qs/tileview/QSCardItemView.smali",
            "miui/systemui/controlcenter/qs/tileview/QSTileItemIconView.smali",
            "miui/systemui/controlcenter/panel/secondary/media/MediaPanelController.smali",
            "miui/systemui/controlcenter/panel/secondary/media/MediaPanelAnimator.smali",
            "com/android/systemui/MiPlayExtentionsKt.smali",
            "com/android/systemui/MiPlayVolumeBar.smali",
            "com/android/systemui/MiPlaySeekBar.smali",
            "com/android/systemui/QSControlMiPlayDetailHeader.smali",
        )
        marker_classes = (
            "miuix/theme/token/ColorBlendToken.smali",
            "miui/systemui/controlcenter/databinding/ToggleSliderItemViewBinding.smali",
        )

        def _find_in_real(real_root: Path, rel: str) -> Path | None:
            for d in sorted((real_root / "smali").glob("classes*")):
                p = d / Path(rel)
                if p.is_file():
                    return p
            return None

        # 1. Full fresh patch + idempotency + real DEX assembly on A17
        a17_root = REPO_ROOT.parent / "MIUISystemUIPlugin_17_apk_src"
        if a17_root.is_dir():
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                p_src = work / "MIUISystemUIPlugin_apk_src"
                copied: dict[str, Path] = {}
                for rel in a17_targets + marker_classes:
                    src_f = _find_in_real(a17_root, rel)
                    self.assertIsNotNone(src_f, f"Missing {rel} in A17")
                    dex_name = src_f.relative_to(a17_root / "smali").parts[0]
                    dst_f = p_src / "smali" / dex_name / Path(rel)
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                    if rel in a17_targets:
                        copied[rel] = dst_f
                for drel in dimens_rels:
                    src_x = a17_root / "resources" / "package_1" / "res" / Path(drel)
                    dst_x = p_src / "resources" / "package_1" / "res" / Path(drel)
                    dst_x.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_x, dst_x)

                s1 = am._handle_plugin_slider_percent(str(work), None)
                s2 = am._handle_plugin_liquid_glass(str(work), None)
                s3 = am._handle_plugin_media_blur(str(work), None)
                self.assertEqual(s1["skipped"], 0, s1)
                self.assertEqual(s2["skipped"], 0, s2)
                self.assertEqual(s3["skipped"], 0, s3)
                self.assertGreaterEqual(s1["applied"], 7, s1)
                self.assertGreaterEqual(s2["applied"], 13, s2)
                self.assertGreaterEqual(s3["applied"], 12, s3)

                pass1 = {rel: p.read_text(encoding="utf-8") for rel, p in copied.items()}
                # Verify XML dimens updated
                val_xml = (p_src / "resources" / "package_1" / "res" / "values" / "dimens.xml").read_text(encoding="utf-8")
                self.assertIn('name="toggle_slider_clip_round_corner_radius">18.0dp<', val_xml)
                self.assertIn('name="brightness_panel_slider_clip_radius_small">16.0dp<', val_xml)
                sw304 = (p_src / "resources" / "package_1" / "res" / "values-sw304dp" / "dimens.xml").read_text(encoding="utf-8")
                self.assertIn('name="toggle_slider_clip_round_corner_radius">14.0dp<', sw304)

                # All 7 helpers staged in a single extension dex (classes3)
                ext_dex = p_src / "smali" / "classes3"
                self.assertTrue(ext_dex.is_dir())
                staged_helpers = sorted(ext_dex.rglob("*.smali"))
                self.assertEqual(len(staged_helpers), 7, [p.name for p in staged_helpers])
                self.assertFalse((p_src / "smali" / "classes4").exists())

                # Verify idempotency on second pass
                s1b = am._handle_plugin_slider_percent(str(work), None)
                s2b = am._handle_plugin_liquid_glass(str(work), None)
                s3b = am._handle_plugin_media_blur(str(work), None)
                self.assertEqual(s1b["applied"], 0, s1b)
                self.assertEqual(s2b["applied"], 0, s2b)
                self.assertEqual(s3b["applied"], 0, s3b)
                pass2 = {rel: p.read_text(encoding="utf-8") for rel, p in copied.items()}
                self.assertEqual(pass1, pass2, "A17 plugin patches not idempotent")

                # Assemble all 17 patched smali + 7 helpers into a real DEX via smali.jar
                if smali_jar.is_file() and shutil.which("java"):
                    stage = work / "dex_stage_a17"
                    for rel, p in copied.items():
                        out = stage / Path(rel)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, out)
                    for hp in staged_helpers:
                        rel_h = hp.relative_to(ext_dex)
                        out = stage / rel_h
                        out.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(hp, out)
                    res = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", "--api", "35", str(stage), "-o", str(work / "a17_plugin.dex")],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if res.returncode != 3221226505:
                        self.assertEqual(res.returncode, 0, f"A17 plugin smali assemble failed:\n{res.stderr}\n{res.stdout}")

        # 1b. Verify A16 (already-patched reference tree) is 100% idempotent with 0 new edits
        a16_root = REPO_ROOT.parent / "MIUISystemUIPlugin_16_apk_src"
        if a16_root.is_dir():
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                p_src = work / "MIUISystemUIPlugin_apk_src"
                copied16: dict[str, Path] = {}
                for rel in a17_targets + marker_classes:
                    src_f = _find_in_real(a16_root, rel)
                    self.assertIsNotNone(src_f, f"Missing {rel} in A16")
                    dex_name = src_f.relative_to(a16_root / "smali").parts[0]
                    dst_f = p_src / "smali" / dex_name / Path(rel)
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                    if rel in a17_targets:
                        copied16[rel] = dst_f
                for drel in dimens_rels:
                    src_x = a16_root / "resources" / "package_1" / "res" / Path(drel)
                    dst_x = p_src / "resources" / "package_1" / "res" / Path(drel)
                    dst_x.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_x, dst_x)

                before16 = {rel: p.read_text(encoding="utf-8") for rel, p in copied16.items()}
                s1 = am._handle_plugin_slider_percent(str(work), None)
                s2 = am._handle_plugin_liquid_glass(str(work), None)
                s3 = am._handle_plugin_media_blur(str(work), None)
                self.assertEqual(s1["applied"], 0, s1)
                self.assertEqual(s2["applied"], 0, s2)
                self.assertEqual(s3["applied"], 0, s3)
                after16 = {rel: p.read_text(encoding="utf-8") for rel, p in copied16.items()}
                self.assertEqual(before16, after16, "A16 already-patched tree was unexpectedly modified")

        # 2. Safe degradation + DEX compile on A15 (volume % + rounded slider dimens work; A16/17-only hooks skip)
        a15_root = REPO_ROOT.parent / "MIUISystemUIPlugin_15_apk_src"
        if a15_root.is_dir():
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                p_src = work / "MIUISystemUIPlugin_apk_src"
                a15_vol_rels = (
                    "com/android/systemui/miui/volume/widget/VolumeBlurFrameLayout.smali",
                    "com/android/systemui/miui/volume/MiuiVolumeSeekBarProgressView.smali",
                )
                copied15: dict[str, Path] = {}
                for rel in a15_vol_rels:
                    src_f = _find_in_real(a15_root, rel)
                    self.assertIsNotNone(src_f, f"Missing {rel} in A15")
                    dex_name = src_f.relative_to(a15_root / "smali").parts[0]
                    dst_f = p_src / "smali" / dex_name / Path(rel)
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_f, dst_f)
                    copied15[rel] = dst_f
                for drel in dimens_rels:
                    src_x = a15_root / "resources" / "package_1" / "res" / Path(drel)
                    dst_x = p_src / "resources" / "package_1" / "res" / Path(drel)
                    dst_x.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_x, dst_x)

                s1 = am._handle_plugin_slider_percent(str(work), None)
                s2 = am._handle_plugin_liquid_glass(str(work), None)
                s3 = am._handle_plugin_media_blur(str(work), None)
                self.assertEqual(s1["applied"], 3, s1)  # VolumeBlurFrameLayout + 2 MiuiVolumeSeekBarProgressView hooks
                self.assertEqual(s2["applied"], 3, s2)  # 3 dimens.xml files
                self.assertEqual(s3["applied"], 0, s3)  # cleanly skipped on A15
                ext_dex15 = p_src / "smali" / "classes3"
                helpers15 = sorted(ext_dex15.rglob("*.smali"))
                self.assertEqual([h.name for h in helpers15], ["VolumeColumnPercentHelper.smali"])

                if smali_jar.is_file() and shutil.which("java"):
                    stage = work / "dex_stage_a15"
                    for rel, p in copied15.items():
                        out = stage / Path(rel)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(p, out)
                    for hp in helpers15:
                        out = stage / hp.relative_to(ext_dex15)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(hp, out)
                    res = subprocess.run(
                        ["java", "-jar", str(smali_jar), "a", "--api", "35", str(stage), "-o", str(work / "a15_plugin.dex")],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if res.returncode != 3221226505:
                        self.assertEqual(res.returncode, 0, f"A15 plugin smali assemble failed:\n{res.stderr}\n{res.stdout}")


if __name__ == "__main__":
    unittest.main()
