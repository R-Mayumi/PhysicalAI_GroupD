"""登録されたPythonと引数だけを組み立てる。動作の中身は既存ファイルへ任せる。"""
from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Literal

Action = Literal['forward', 'backward', 'left', 'right', 'stop', 'stand', 'sit',
                 'wait', 'inspect_surroundings', 'shake_hand', 'sit_down']
Feature = Literal['camera_view', 'camera_check', 'hand_detect', 'hand_turn', 'hand_follow', 'pose_check']
FIELDS = {
    'forward': ('distance_m', 'speed_mps', 'duration_s'),
    'backward': ('distance_m', 'speed_mps', 'duration_s'),
    'left': ('angle_rad', 'angular_speed_rad_s', 'duration_s'),
    'right': ('angle_rad', 'angular_speed_rad_s', 'duration_s'),
    'wait': ('duration_s',),
    **{name: () for name in ('stop', 'stand', 'sit', 'sit_down', 'shake_hand', 'inspect_surroundings')},
}
NAVIGATION_SESSION = Path(__file__).with_name('navigation_session.py')

FEATURES = {
    'camera_view': ('camera/go2_camera.py', []),
    'camera_check': ('camera/go2_camera.py', ['--check']),
    'hand_detect': ('hand_tracker/test/hand_detect.py', []),
    'hand_turn': ('hand_tracker/test/track_turn.py', []),
    'hand_follow': ('hand_tracker/main.py', []),
    'pose_check': ('navigation/check_pose.py', []),
}


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('有限の数値を指定してください。')
    return value


@dataclass
class Routes:
    root: Path
    mode: str = 'mock'
    net_if: str | None = None
    calibration: Path | None = None

    state_policy: Path | None = None
    log_dir: Path | None = None

    perception_python: str | None = None
    mode3_config: Path | None = None

    def connection(self):
        return ['--net-if', self.net_if] if self.net_if else []

    def action(self, name, params):
        if name not in FIELDS or set(params) - set(FIELDS[name]):
            raise ValueError('未対応のactionまたは引数です。')
        for value in params.values():
            if value is not None:
                finite(value)
        # 数値の補完・全上限検査は既存CLIが実機接続より前に行う。
        document = {'schema_version': '1.0', 'actions': [
            {'action': name, 'params': {field: params.get(field) for field in FIELDS[name]}}]}
        args = ['--mode', self.mode, *self.connection()]
        for flag, value in (('--state-policy', self.state_policy), ('--log-dir', self.log_dir)):
            if value:
                args += [flag, str(value.expanduser().resolve())]
        if self.calibration:
            args += ['--lidar-calibration', str(self.calibration)]
        return self.root/'go2_voice_Yoshida.py', args, document

    def goto_location(self, location):
        from navigation_targets import validate_destination
        validate_destination(self.root, location)
        for relative in ('make_code/navigation/goto.py','make_code/perception/mode3.py'):
            if not (self.root/relative).is_file():
                raise ValueError(f'呼び出し先がありません：{relative}')
        args = ['--project-root', str(self.root), '--mode', self.mode, '--location', location, *self.connection()]
        for flag, value in (('--perception-python', self.perception_python), ('--mode3-config', self.mode3_config), ('--log-dir', self.log_dir)):
            if value:
                args += [flag, str(value)]
        return NAVIGATION_SESSION, args, None

    def goto_pose(self, x, y, yaw):
        x, y, yaw = (finite(v) for v in (x, y, yaw))
        # 負数も必ず位置引数にする。シェルは使用しない。
        return self.root/'make_code/navigation/go2_goto.py', [*self.connection(), '--', str(x), str(y), str(yaw)], None

    def feature(self, name):
        if name not in FEATURES:
            raise ValueError('未登録の機能です。')
        relative, args = FEATURES[name]
        script = self.root/'make_code'/relative
        if name.startswith('camera') and not script.is_file():
            script = self.root/'make_code/go2_camera.py'  # 移動前の配置にも対応
        return script, [*args, *self.connection()], None

    def launch(self, route, request_file):
        script, args, document = route
        if not script.is_file():
            raise ValueError(f'呼び出し先がありません：{script}。対象のmake_codeを配置してください。')
        if document is not None:
            request_file.write_text(json.dumps(document, allow_nan=False), encoding='utf-8')
            return [str(script), *args, '--input-json', str(request_file)]
        if script == NAVIGATION_SESSION:
            return [str(script), *args]  # 内部でmockを処理し、2つの起動予定を返す。
        if self.mode == 'mock':
            return [str(Path(__file__).with_name('mock_action.py')), str(script), *args]
        return [str(script), *args]
