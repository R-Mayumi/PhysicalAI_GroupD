"""ROSを読み込まず、goto.pyと同じ新旧map.json形式を検査する。"""
import json
import math
from pathlib import Path


def destinations(root):
    path = Path(root)/'make_code/navigation/map.json'
    if not path.is_file():
        return {}
    # AI入力用のJSONと同様に、重複キー・非有限数値を拒否する。
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('map.jsonのキーが重複しています。')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('map.jsonの数値が有限ではありません。')
    def decimal(value):
        number = float(value)
        return number if math.isfinite(number) else invalid(value)
    result = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs,
                        parse_constant=invalid, parse_float=decimal)
    if not isinstance(result, dict):
        raise ValueError('map.jsonはJSONオブジェクトにしてください。')
    regions = result.get('region')
    if isinstance(regions, dict) and not all(
            key in regions and not isinstance(regions[key], dict) for key in ('x','y','yaw')):
        return regions
    return result


def validate_destination(root, location):
    if not isinstance(location, str) or not location.strip() or len(location) > 80 or location.startswith('-'):
        raise ValueError('登録済みの目的地名を指定してください。')
    target = destinations(root).get(location)
    if not isinstance(target, dict) or not {'x','y','yaw'} <= target.keys():
        raise ValueError(f'目的地「{location}」はmap.jsonに登録されていません。')
    if any(type(target[key]) not in (int,float) or not math.isfinite(target[key]) for key in ('x','y','yaw')):
        raise ValueError('目的地のx/y/yawは有限の数値にしてください。')
    return target
