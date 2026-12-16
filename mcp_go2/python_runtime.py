"""仮想環境のPythonへのリンクを保ち、機能ごとの実行環境を選ぶ。"""
from pathlib import Path


def executable_path(value):
    # resolve()するとvenv/bin/pythonが基底Pythonになり、venvの依存を失う。
    return str(Path(value).expanduser().absolute()) if '/' in value else value


def perception_python(root, explicit=None, fallback=None):
    if explicit:
        return executable_path(explicit)
    bundled = Path(root)/'make_code/perception/data/speaker_env/bin/python'
    if bundled.is_file():
        return str(bundled.absolute())
    return fallback
