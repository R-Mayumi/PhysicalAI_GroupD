"""Read and validate the shared hand-tracker configuration."""

from __future__ import annotations

from dataclasses import dataclass, fields
import math
from pathlib import Path

import yaml


CONFIG_PATH = Path(__file__).resolve().parents[1] / 'config.yaml'


@dataclass(frozen=True)
class Settings:
    model_path: Path
    net_if: str | None
    stop_size: float | None
    max_forward_speed_mps: float
    slowdown_start_ratio: float
    yaw_gain: float
    max_yaw_speed_rad_s: float
    yaw_deadband: float
    min_gesture_score: float
    confirm_seconds: float
    max_frame_age_seconds: float
    max_state_age_seconds: float


def validate_stop_size(value):
    if value is None:
        return
    if (type(value) not in (int, float) or not 0 < value <= math.sqrt(2)):
        raise ValueError('stop_size は null または 0 より大きく √2 以下の数値にしてください。')


def load_settings(path):
    path = path.resolve()
    data = yaml.safe_load(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError('設定は「項目名: 値」の形式で記述してください。')

    keys = {field.name for field in fields(Settings)}
    missing = keys - data.keys()
    unknown = data.keys() - keys
    if missing or unknown:
        items = ', '.join(sorted(str(key) for key in missing | unknown))
        raise ValueError(f'設定項目の不足または誤記があります: {items}')

    model = data['model_path']
    if not isinstance(model, str) or not model.strip():
        raise ValueError('model_path にモデルのファイルパスを指定してください。')
    data['model_path'] = path.parent / model
    if not data['model_path'].is_file():
        raise ValueError(f'モデルファイルが見つかりません: {data["model_path"]}')

    interface = data['net_if']
    if interface is not None and (not isinstance(interface, str) or not interface.strip()):
        raise ValueError('net_if は null またはネットワークインターフェース名にしてください。')
    if interface is not None:
        data['net_if'] = interface.strip()
    validate_stop_size(data['stop_size'])

    positive = ('max_forward_speed_mps', 'yaw_gain', 'max_yaw_speed_rad_s',
                'max_frame_age_seconds', 'max_state_age_seconds')
    for key in (*positive, 'slowdown_start_ratio', 'yaw_deadband',
                'min_gesture_score', 'confirm_seconds'):
        value = data[key]
        if type(value) not in (int, float) or not -math.inf < value < math.inf:
            raise ValueError(f'{key} は有限の数値にしてください。')
    for key in positive:
        if data[key] <= 0:
            raise ValueError(f'{key} は 0 より大きくしてください。')
    if not 0 <= data['slowdown_start_ratio'] < 1:
        raise ValueError('slowdown_start_ratio は 0 以上 1 未満にしてください。')
    if not 0 <= data['yaw_deadband'] < 0.5:
        raise ValueError('yaw_deadband は 0 以上 0.5 未満にしてください。')
    if not 0 <= data['min_gesture_score'] <= 1:
        raise ValueError('min_gesture_score は 0 以上 1 以下にしてください。')
    if data['confirm_seconds'] < 0:
        raise ValueError('confirm_seconds は 0 以上にしてください。')
    return Settings(**data)


def parse_settings(parser, path):
    try:
        return load_settings(path)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(f'{path}: {exc}')


def add_config_argument(parser):
    parser.add_argument('--config', type=Path, default=CONFIG_PATH, help='設定ファイルのパス')
