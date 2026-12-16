#!/usr/bin/env python3
"""Repository integrity, shell syntax, LF line ending, and workflow checks."""

from __future__ import annotations

import os
import py_compile
import re
import shutil
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MAX_FILE_BYTES = 99 * 1024 * 1024  # 99 MiB


def _find_bash() -> str | None:
    for candidate in (
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files\Git\usr\bin\bash.exe",
    ):
        if os.path.isfile(candidate):
            return candidate
    return shutil.which("bash")


class TestRepoAndShellScripts(unittest.TestCase):
    def test_no_files_exceed_github_limit(self) -> None:
        oversized = []
        for path in REPO_ROOT.rglob("*"):
            if ".git" in path.parts or not path.is_file():
                continue
            size = path.stat().st_size
            if size >= MAX_FILE_BYTES:
                oversized.append((str(path.relative_to(REPO_ROOT)), size))
        self.assertEqual(oversized, [], f"Files >= 99 MiB found: {oversized}")

    def test_no_leftover_patch_or_mod_paths(self) -> None:
        forbidden = [
            "ur_mods",
            "scripts/run_ur_mods.py",
            "scripts/prepare_assets.py",
            "packROM.sh",
            "bin/App",
            "bin/gms",
            "bin/fonts",
            "bin/media",
            "bin/overlay_language",
            "bin/script2flash",
        ]
        present = [rel for rel in forbidden if (REPO_ROOT / rel).exists()]
        self.assertEqual(present, [], f"Forbidden heavy/legacy paths still present: {present}")

        required_assets = [
            "bin/apktool/baksmali.jar",
            "bin/apktool/smali.jar",
            "bin/apktool/APKEditor.jar",
            "bin/redivision/redivision.jar",
            "bin/notification/Build.smali",
            "bin/dfs/SettingsHelper.smali",
            "bin/wukong_toolbox/framework/com/ur/manager/UrFrameworkBridge.smali",
            "bin/maxfps/ForceMaxFps.smali",
            "bin/themal/thermalzk/ThermalHook.smali",
            "bin/logo/layout/miui_version_card.xml",
            "bin/settings_hero/assets/ur_hero_bg.mp4",
            "bin/settings_account_banner/assets/fonts/Evolve-Sans-Bold.otf",
            "bin/debloat/debloat.txt",
            "bin/Move data-app to priv-app/List.txt",
            "bin/prop/build.prop",
            "bin/q_fix/q_fix",
            "bin/flash/cust.img",
            "bin/flash/UR_Flashing_Tool_Windows.bat",
        ]
        missing = [rel for rel in required_assets if not (REPO_ROOT / rel).is_file()]
        self.assertEqual(missing, [], f"Missing required mod assets: {missing}")

    def test_text_scripts_have_lf_line_endings(self) -> None:
        crlf_files = []
        for ext in ("*.sh", "*.py", "*.yml", "*.env"):
            for path in REPO_ROOT.rglob(ext):
                if ".git" in path.parts or "__pycache__" in path.parts:
                    continue
                data = path.read_bytes()
                if b"\r\n" in data:
                    crlf_files.append(str(path.relative_to(REPO_ROOT)))
        self.assertEqual(crlf_files, [], f"CRLF found in: {crlf_files}")

    def test_bash_syntax_check(self) -> None:
        bash = _find_bash()
        self.assertIsNotNone(bash, "bash executable not found")
        sh_files = [p for p in REPO_ROOT.rglob("*.sh") if ".git" not in p.parts]
        self.assertTrue(sh_files, "Expected at least one .sh file")
        for sh in sh_files:
            proc = subprocess.run([bash, "-n", str(sh)], capture_output=True, text=True)
            self.assertEqual(
                proc.returncode,
                0,
                f"bash -n failed for {sh.relative_to(REPO_ROOT)}:\n{proc.stderr}",
            )

    def test_python_files_compile(self) -> None:
        py_files = [
            p for p in REPO_ROOT.rglob("*.py")
            if ".git" not in p.parts and "__pycache__" not in p.parts
        ]
        self.assertTrue(py_files)
        for pyf in py_files:
            py_compile.compile(str(pyf), doraise=True)

    def test_workflow_and_config_sanity(self) -> None:
        workflow = (REPO_ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        self.assertNotIn("sudo -E", workflow)
        self.assertNotIn("/etc/apt/sources.list.d", workflow)
        self.assertIn("sudo env", workflow)
        self.assertIn("actions/checkout@v5", workflow)
        self.assertIn("easimon/maximize-build-space@master", workflow)
        self.assertIn("openjdk-17-jdk-headless", workflow)
        self.assertIn("gh release download assets-v1", workflow)
        self.assertIn("App_OS1_14.zip", workflow)
        self.assertIn("App_OS4_17.zip", workflow)
        self.assertIn("mod_overrides:", workflow)
        self.assertIn("scripts/apply_mod_overrides.py", workflow)
        self.assertIn("--break-system-packages", workflow)
        self.assertIn('python3 notify.py start "$GITHUB_REPOSITORY" "$INPUT_URL"', workflow)
        self.assertIn('python3 notify.py "$BUILD_STATUS" "$GITHUB_REPOSITORY" "$INPUT_URL"', workflow)
        self.assertNotIn("python3 notify.py finish", workflow)
        for line in workflow.splitlines():
            if line.lstrip().startswith("if:"):
                self.assertNotIn("secrets.", line, f"GitHub Actions disallows secrets in step if: {line}")

        cfg = (REPO_ROOT / "config.env").read_text(encoding="utf-8")
        self.assertIn("gdrive_folder_id=1hxTHOs5ua7Q5uWs236hGW_6X7jxaifKq", cfg)
        self.assertIn("telegram_channel_id=-1004429951125", cfg)
        self.assertIn("enable_framework_mods=true", cfg)
        self.assertIn("enable_apk_mods=true", cfg)
        self.assertIn("enable_system_mods=true", cfg)

        upload_sh = (REPO_ROOT / "uploadROM.sh").read_text(encoding="utf-8")
        self.assertIn('build_type="Full"', upload_sh)
        self.assertIn('build_type="PureStock"', upload_sh)
        self.assertIn('os_folder="$rom_os"', upload_sh)
        self.assertIn('drive_target_path="${device_code}/${os_folder}/"', upload_sh)
        self.assertIn(
            'final_name="HyperUR_${device_code}_${base_rom_code}_${android_ver}_${current_date}.zip"',
            upload_sh,
        )
        self.assertIn('zip -r -X "$output_file" ./*', upload_sh)
        self.assertNotIn("md5sum", upload_sh)
        self.assertIn("HyperUR/super.img", upload_sh)

        gitattrs = (REPO_ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("*.bat binary", gitattrs)
        self.assertIn("*.exe binary", gitattrs)
        self.assertIn("*.dll binary", gitattrs)

        bat_bytes = (REPO_ROOT / "bin" / "flash" / "UR_Flashing_Tool_Windows.bat").read_bytes()
        self.assertIn(b"\r\n", bat_bytes)
        self.assertIsNone(re.search(rb"(?<!\r)\n", bat_bytes), "UR_Flashing_Tool_Windows.bat must use CRLF")

    def test_upload_rom_filename_format_and_android_fallback(self) -> None:
        bash = _find_bash()
        self.assertIsNotNone(bash, "bash executable not found")
        script = r'''
set -euo pipefail
resolve_name() {
    local device_code="$1"
    local base_rom_code="$2"
    local android_ver="$3"
    local current_date="$4"
    android_ver="${android_ver%.0}"
    if [[ -z "$android_ver" && "$base_rom_code" =~ \.([A-Z])[A-Z]{6}$ ]]; then
        case "${BASH_REMATCH[1]}" in
            W) android_ver="16" ;;
            V) android_ver="15" ;;
            U) android_ver="14" ;;
            T) android_ver="13" ;;
            S) android_ver="12" ;;
            R) android_ver="11" ;;
        esac
    fi
    [[ -z "$android_ver" ]] && android_ver="Unknown"
    echo "HyperUR_${device_code}_${base_rom_code}_${android_ver}_${current_date}.zip"
}
resolve_name "AURORA" "OS3.0.308.0.WNACNXM" "16" "06122026"
resolve_name "AURORA" "OS3.0.308.0.WNACNXM" "16.0" "06122026"
resolve_name "AURORA" "OS3.0.308.0.WNACNXM" "" "06122026"
resolve_name "FUXI" "OS2.0.215.0.VMCCNXM" "" "06122026"
'''
        proc = subprocess.run([bash, "-c", script], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        self.assertEqual(
            lines,
            [
                "HyperUR_AURORA_OS3.0.308.0.WNACNXM_16_06122026.zip",
                "HyperUR_AURORA_OS3.0.308.0.WNACNXM_16_06122026.zip",
                "HyperUR_AURORA_OS3.0.308.0.WNACNXM_16_06122026.zip",
                "HyperUR_FUXI_OS2.0.215.0.VMCCNXM_15_06122026.zip",
            ],
        )

    def test_apply_mod_overrides_allowlist_and_update(self) -> None:
        import importlib.util
        import tempfile

        mod_path = REPO_ROOT / "scripts" / "apply_mod_overrides.py"
        spec = importlib.util.spec_from_file_location("apply_mod_overrides", mod_path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        # Ensure every boolean mod key in config.env (except upload_gdrive) is in ALLOWED_MOD_KEYS
        cfg_lines = (REPO_ROOT / "config.env").read_text(encoding="utf-8").splitlines()
        cfg_bool_keys = {
            ln.split("=", 1)[0].strip()
            for ln in cfg_lines
            if ln.strip() and not ln.strip().startswith("#") and "=" in ln
            and ln.split("=", 1)[1].strip() in ("true", "false")
            and ln.split("=", 1)[0].strip() != "upload_gdrive"
        }
        self.assertEqual(cfg_bool_keys, set(mod.ALLOWED_MOD_KEYS))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_cfg = Path(tmp) / "config.env"
            tmp_cfg.write_bytes((REPO_ROOT / "config.env").read_bytes())

            applied, ignored = mod.apply_overrides_to_config(
                tmp_cfg,
                "fonts_mod=false,enable_joyose_mods=false,dark_app_mode=FALSE,"
                "gdrive_folder_id=hacked,unknown_key=false,badtoken,auto_prop=maybe",
            )
            self.assertEqual(
                applied,
                {
                    "fonts_mod": "false",
                    "enable_joyose_mods": "false",
                    "dark_app_mode": "false",
                },
            )
            self.assertEqual(
                ignored,
                ["gdrive_folder_id=hacked", "unknown_key=false", "badtoken", "auto_prop=maybe"],
            )
            updated_bytes = tmp_cfg.read_bytes()
            self.assertNotIn(b"\r\n", updated_bytes)
            updated = updated_bytes.decode("utf-8")
            self.assertIn("fonts_mod=false\n", updated)
            self.assertIn("enable_joyose_mods=false\n", updated)
            self.assertIn("dark_app_mode=false\n", updated)
            self.assertIn("gdrive_folder_id=1hxTHOs5ua7Q5uWs236hGW_6X7jxaifKq\n", updated)
            self.assertIn("auto_prop=true\n", updated)


if __name__ == "__main__":
    unittest.main()
