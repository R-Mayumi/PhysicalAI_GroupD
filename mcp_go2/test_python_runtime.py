"""仮想環境のPythonを基底Pythonへ置き換えずに起動できるか検査する。"""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
import venv

from python_runtime import executable_path
import voice_client


class PythonRuntimeTests(unittest.TestCase):
    def test_selected_venv_keeps_its_installed_modules(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = Path(directory)/'recording_env'
            venv.EnvBuilder(with_pip=False).create(environment)
            packages = environment/f'lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages'
            (packages/'go2_runtime_probe.py').write_text('VALUE = "venv dependencies preserved"\n')
            python = environment/'bin/python'
            result = subprocess.run([executable_path(str(python)), '-c',
                'import go2_runtime_probe; print(go2_runtime_probe.VALUE)'],
                capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), 'venv dependencies preserved')

    def test_voice_client_preserves_both_explicit_venv_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            robot = root/'robot/bin/python'
            perception = root/'perception/bin/python'
            for python in (robot, perception):
                python.parent.mkdir(parents=True)
                python.symlink_to(sys.executable)
            runner = AsyncMock(return_value={'job':{'exit_code':0}})
            output = io.StringIO()
            with patch.object(voice_client, 'run', runner), redirect_stdout(output):
                result = voice_client.main(['--text','止まって', '--robot-python',str(robot),
                    '--perception-python',str(perception)])
            self.assertEqual(result, 0)
            args = runner.call_args.args[0]
            self.assertEqual(args.robot_python, str(robot))
            self.assertEqual(args.perception_python, str(perception))
            self.assertEqual(json.loads(output.getvalue())['job']['exit_code'], 0)
