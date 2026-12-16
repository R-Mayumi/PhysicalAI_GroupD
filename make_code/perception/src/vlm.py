"""OpenRouterへの画像付き推論と、ツール要求の検証。"""

import base64
from dataclasses import dataclass
from decimal import Decimal
import json
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .perception_settings import DEFAULT_MODEL
from .world_state import Event, Scene, ShortText, Speak, StrictModel, WorldState


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
REQUEST_TIMEOUT_SECONDS = 15
MAX_TOKENS = 2048
TOOL_MODELS = {"update_world_state": Scene, "speak": Speak, "record_event": Event}
TOOL_DESCRIPTIONS = {
    "update_world_state": "最新の画像に基づく環境の短い要約と現在の危険候補。毎回1回呼ぶ。",
    "speak": "推論ごとに1回、短い日本語で発話する。危険候補の警告はkind=warningと今回のhazard_key、環境説明はkind=descriptionとhazard_key=空文字列を使う。同じ状況も繰り返し伝えてよい。",
    "record_event": "重要な新しい出来事、または明確な変化を記録する。最大3回呼ぶ。",
}


class InferenceError(RuntimeError):
    """推論またはツール引数の検証に失敗した。"""


class OpenRouterCredentialsError(InferenceError):
    """連続実行中も再試行せず終了する認証エラー。"""


class Description(StrictModel):
    text: ShortText


@dataclass(frozen=True)
class Frame:
    number: int
    captured_at: str
    received_at: float
    jpeg: bytes


@dataclass(frozen=True)
class Actions:
    scene: Scene
    speech: Speak | None
    events: list[Event]


def tool_definition(name, model, description):
    schema = model.model_json_schema()
    definitions = schema.get("$defs", {})

    def parameters(node):
        # Geminiの関数宣言には共通の項目だけを送り、厳密な検証はPythonで行う。
        if "$ref" in node:
            return parameters(definitions[node["$ref"].rsplit("/", 1)[-1]])
        result = {key: node[key] for key in ("type", "description", "required", "enum") if key in node}
        if "properties" in node:
            result["properties"] = {key: parameters(value) for key, value in node["properties"].items()}
        if "items" in node:
            result["items"] = parameters(node["items"])
        return result

    return {"type": "function", "function": {
        "name": name, "description": description, "parameters": parameters(schema),
    }}


TOOLS = [tool_definition(name, model, TOOL_DESCRIPTIONS[name]) for name, model in TOOL_MODELS.items()]
DESCRIPTION_TOOLS = [tool_definition("speak", Description, "現在見えている環境の短い日本語説明。1回呼ぶ。")]


def request_payload(model: str, prompt: str, mode: int, frames: list[Frame], state: WorldState | None = None) -> dict:
    content = []
    if mode != 1:
        if state is None:
            raise InferenceError("監視モードにはWorld Stateが必要です。")
        context = {"mode": mode, "camera": "front_rgb", "previous_world_state": state.snapshot()}
        content.append({"type": "text", "text": json.dumps(context, ensure_ascii=False)})
    for frame in frames:
        if mode != 1:
            content.append({"type": "text", "text": f"フレーム {frame.number} 撮影時刻 {frame.captured_at}"})
        image = base64.b64encode(frame.jpeg).decode("ascii")
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}})
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": content}],
        "tools": DESCRIPTION_TOOLS if mode == 1 else TOOLS,
        "tool_choice": "required",
        "provider": {"require_parameters": True},
        "max_tokens": MAX_TOKENS,
    }
    if model == DEFAULT_MODEL:
        payload["reasoning"] = {"effort": "minimal"}
    return payload


def request_tools(api_key: str, payload: dict, record_cost: Callable[[Decimal | None], None] | None = None) -> list:
    request = Request(OPENROUTER_URL, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                      headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    result = None
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            result = json.load(response, parse_float=Decimal)
    except HTTPError as exc:
        with exc:
            if exc.code in (401, 402, 403):
                raise OpenRouterCredentialsError(f"OpenRouter HTTP {exc.code}。APIキー、残高、アクセス設定を確認してください。") from None
            raise InferenceError(f"OpenRouter HTTP {exc.code}") from None
    except (URLError, TimeoutError, OSError) as exc:
        raise InferenceError(f"OpenRouterとの通信に失敗しました（{type(exc).__name__}）。") from None
    except (ValueError, UnicodeError):
        raise InferenceError("OpenRouterの応答をJSONとして読み取れませんでした。") from None
    finally:
        if record_cost is not None:
            usage = result.get("usage") if isinstance(result, dict) else None
            amount = usage.get("cost") if isinstance(usage, dict) else None
            cost = Decimal(amount) if type(amount) is int or isinstance(amount, Decimal) else None
            record_cost(cost if cost is not None and cost.is_finite() and cost >= 0 else None)

    try:
        choice = result["choices"][0]
        if choice.get("finish_reason") in {"length", "content_filter", "error"}:
            raise InferenceError("モデルがツール要求を完了できませんでした。")
        return choice["message"]["tool_calls"]
    except (KeyError, IndexError, TypeError, AttributeError):
        raise InferenceError("OpenRouterの応答にツール要求がありません。") from None


def parse_call(call, models):
    try:
        if call["type"] != "function":
            raise ValueError
        function = call["function"]
        name = function["name"]
        args = function["arguments"]
        if not isinstance(args, str) or len(args) > 16000:
            raise ValueError
        return name, models[name].model_validate_json(args)
    except (KeyError, TypeError, ValueError):
        raise InferenceError("未定義のツール、または不正なツール引数を受け取りました。") from None


def validate_description(calls: list) -> Description:
    if not isinstance(calls, list) or len(calls) != 1:
        raise InferenceError("Mode 1 には説明の読み上げが1件必要です。")
    _, description = parse_call(calls[0], {"speak": Description})
    return description


def validate_actions(calls: list) -> Actions:
    if not isinstance(calls, list) or not 1 <= len(calls) <= 5:
        raise InferenceError("ツール要求は1〜5件である必要があります。")

    validated = {name: [] for name in TOOL_MODELS}
    for call in calls:
        name, result = parse_call(call, TOOL_MODELS)
        validated[name].append(result)

    scenes, speeches, events = (validated[name] for name in TOOL_MODELS)
    if len(scenes) != 1 or len(speeches) > 1 or len(events) > 3:
        raise InferenceError("ツールの呼び出し回数が仕様と一致しません。")
    scene = scenes[0]
    speech = speeches[0] if speeches else None
    hazard_keys = {hazard.key for hazard in scene.hazards}
    if len(hazard_keys) != len(scene.hazards) or len({event.key for event in events}) != len(events):
        raise InferenceError("同じ応答の中で危険候補またはイベントのkeyが重複しています。")
    if speech is not None:
        if speech.kind == "warning" and speech.hazard_key not in hazard_keys:
            raise InferenceError("警告は今回観測した危険候補と対応している必要があります。")
        if speech.kind == "description" and speech.hazard_key:
            raise InferenceError("環境説明のhazard_keyは空文字列にしてください。")
    return Actions(scene, speech, events)
