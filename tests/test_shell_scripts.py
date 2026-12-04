#!/usr/bin/env python3
"""Static & CI safety checks for UR-SOURCE-Action."""
from __future__ import annotations

import os
import py_compile
import shutil
import subprocess
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_GIT_FILE_BYTES = 99 * 1024 * 1024


class TestShellScriptsAndRepo(unittest.TestCase):
    def test_no_file_exceeds_github_limit(self):
        oversize = []
        skip_dirs = {'.git', '__pycache__', 'build', 'out'}
        for root, dirs, files in os.walk(REPO_ROOT):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for fname in files:
                p = os.path.join(root, fname)
                sz = os.path.getsize(p)
                if sz >= MAX_GIT_FILE_BYTES:
                    oversize.append((sz, os.path.relpath(p, REPO_ROOT)))
        self.assertEqual(oversize, [], msg=f'Files >= 99MB found: {oversize}')

    def test_shell_scripts_have_lf_line_endings(self):
        crlf_files = []
        for root, dirs, files in os.walk(REPO_ROOT):
            dirs[:] = [d for d in dirs if d not in {'.git', '.specify'}]
            for fname in files:
                if fname.endswith('.sh'):
                    p = os.path.join(root, fname)
                    with open(p, 'rb') as f:
                        if b'\r\n' in f.read():
                            crlf_files.append(os.path.relpath(p, REPO_ROOT))
        self.assertEqual(crlf_files, [], msg=f'CRLF found in shell scripts: {crlf_files}')

    def test_bash_syntax_if_available(self):
        git_bash = r'C:\Program Files\Git\bin\bash.exe'
        bash = git_bash if os.path.isfile(git_bash) else shutil.which('bash')
        if not bash:
            self.skipTest('bash not available on host')
        sh_files = []
        for root, dirs, files in os.walk(REPO_ROOT):
            dirs[:] = [d for d in dirs if d not in {'.git', '.specify'}]
            for fname in files:
                if fname.endswith('.sh'):
                    sh_files.append(os.path.join(root, fname))
        self.assertTrue(sh_files)
        for p in sh_files:
            res = subprocess.run([bash, '-n', p], capture_output=True)
            out = (res.stdout + res.stderr).decode('utf-8', errors='replace').replace('\x00', '')
            if 'E_ACCESSDENIED' in out or 'no installed distributions' in out:
                self.skipTest('Windows WSL bash stub unavailable')
            self.assertEqual(res.returncode, 0, msg=f'bash -n failed for {p}: {out}')

    def test_python_files_compile(self):
        targets = [
            os.path.join(REPO_ROOT, 'ur_mods', '__init__.py'),
            os.path.join(REPO_ROOT, 'ur_mods', 'engine.py'),
            os.path.join(REPO_ROOT, 'scripts', 'prepare_assets.py'),
            os.path.join(REPO_ROOT, 'scripts', 'run_ur_mods.py'),
            os.path.join(REPO_ROOT, 'notify.py'),
            os.path.join(REPO_ROOT, 'upload_rom_api.py'),
        ]
        for p in targets:
            py_compile.compile(p, doraise=True)

    def test_workflow_yml_structure(self):
        yml_path = os.path.join(REPO_ROOT, '.github', 'workflows', 'build.yml')
        self.assertTrue(os.path.isfile(yml_path))
        with open(yml_path, 'r', encoding='utf-8') as f:
            content = f.read()
        for required_key in (
            'workflow_dispatch:',
            'input_url:',
            'install_mods:',
            'install_toolbox:',
            'install_gms:',
            'install_fonts:',
            'upload_gdrive:',
            'custom_settings:',
            'build.sh',
            'packROM.sh',
            'uploadROM.sh',
        ):
            self.assertIn(required_key, content)
        self.assertNotIn('port_url', content)
        self.assertNotIn('portROM.sh', content)
        self.assertNotIn('/etc/apt/sources.list.d', content)
        self.assertNotIn('sudo -E', content)
        self.assertIn('sudo env ', content)
        self.assertIn('sudo pip3 install --break-system-packages --ignore-installed', content)
        self.assertIn('-1004429951125', content)
        self.assertIn('1IqrHxFh2b9WIVmUz2bMjHw_lfS0xBIlI', content)

        with open(os.path.join(REPO_ROOT, 'config.env'), 'r', encoding='utf-8') as f:
            cfg = f.read()
        self.assertIn('gdrive_folder_id=1IqrHxFh2b9WIVmUz2bMjHw_lfS0xBIlI', cfg)
        self.assertIn('telegram_channel_id=-1004429951125', cfg)

        with open(os.path.join(REPO_ROOT, 'uploadROM.sh'), 'r', encoding='utf-8') as f:
            up = f.read()
        self.assertIn('drive_target_path="${device_code}/"', up)

        with open(os.path.join(REPO_ROOT, 'packROM.sh'), 'r', encoding='utf-8') as f:
            pk = f.read()
        self.assertIn('Patch fs_config & file_contexts', pk)
        self.assertIn('Repack partition xong:', pk)
        self.assertIn('Phân vùng pack thất bại', pk)

    def test_notify_gracefully_skips_without_secrets(self):
        env = dict(os.environ)
        env.pop('TELEGRAM_BOT_TOKEN', None)
        env.pop('TELEGRAM_CHANNEL_ID', None)
        res = subprocess.run(
            ['python', os.path.join(REPO_ROOT, 'notify.py'), 'start', 'owner/repo', 'https://example.com/rom.zip'],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        # Clean up any temp txt written by notify.py
        for fn in ('telegram_build_id.txt',):
            fp = os.path.join(REPO_ROOT, 'bin', 'ddevice', fn)
            if os.path.exists(fp):
                os.remove(fp)


if __name__ == '__main__':
    unittest.main()
