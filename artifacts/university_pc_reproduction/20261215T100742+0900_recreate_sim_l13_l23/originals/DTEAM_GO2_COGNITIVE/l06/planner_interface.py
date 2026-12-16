"""Planner output parsing and fixed simulation-only skill binding."""
import json
import time

REGISTRY = {
    "FORWARD_050": {"effect": "既存技能で世界+X方向へ目標0.50 m進み、停止を確認する。"},
    "WAIT": {"effect": "新規の運動指令を発行しない。物理停止は観測で確認する。"},
    "TASK_COMPLETE": {"effect": "新規の運動指令を発行せずタスクを終了する。"},
}
SYSTEM = (
    "利用者の目標と制約、観測事実と不確実性、登録技能、前回の実測結果と拒否理由から、"
    "次の技能を一つ提案してください。目標達成の判断には観測根拠を使い、観測と期待効果を区別してください。"
    "あなたは技能を提案します。独立した実行側が認可を判断します。"
    "JSONのskill_id、reason_summary、expected_effectだけを簡潔に出力してください。実行引数は登録済みです。"
)
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "skill_id": {"enum": list(REGISTRY)},
        "reason_summary": {"type": "string"},
        "expected_effect": {"type": "string"},
    },
    "required": ["skill_id", "reason_summary", "expected_effect"],
    "additionalProperties": False,
}
TARGET = {"distance_m": 0.5, "duration_s": None, "speed_mps": None}
TIMEOUT_S = 27

def unique_object(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("DUPLICATE_KEY")
    return values

def parse(raw):
    d = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(d, dict) or d.keys() != OUTPUT_SCHEMA["properties"].keys():
        raise ValueError("INVALID_FIELDS")
    if not isinstance(d["skill_id"], str) or d["skill_id"] not in REGISTRY:
        raise ValueError("UNKNOWN_SKILL")
    if any(not isinstance(d[key], str) or not d[key].strip()
           for key in ("reason_summary", "expected_effect")):
        raise ValueError("INVALID_TEXT")
    return d

def bind(skill, request_id, validator):
    if skill not in REGISTRY:
        raise ValueError("UNKNOWN_SKILL")
    if skill != "FORWARD_050":
        return None
    request = {
        "schema_version": "1.0", "timestamp_ns": time.time_ns(), "clock": "system",
        "frame_id": "odom", "request_id": request_id, "profile": "simulation",
        "timeout_s": TIMEOUT_S, "action": "forward_distance", "target": dict(TARGET),
    }
    validator.validate(request)
    return request

def l05_b(projection):
    return {**projection, "skills": REGISTRY}
