"""共通のVLM・音声設定とモード別の画像・推論設定。"""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import Field
import yaml

from .world_state import StrictModel


DEFAULT_MODEL = "google/gemini-3.1-flash-lite"


@dataclass(frozen=True)
class ModeSettings:
    frames: int
    frame_interval_seconds: float
    inference_interval_seconds: float
    max_result_age_seconds: float
    warning_cooldown_seconds: float = 0


class MonitoringSettings(StrictModel):
    frames: int = Field(ge=2, le=24)
    capture_fps: float | None = Field(default=None, gt=0)
    inference_interval_seconds: float = Field(gt=0)
    window_seconds: float | None = Field(default=None, gt=0)  # 旧設定ファイルとの互換用


class Settings(StrictModel):
    model: str = Field(default=DEFAULT_MODEL, min_length=1)
    speech_connection: Literal["persistent", "per_utterance"] = "persistent"
    speech_volume: int | None = Field(default=None, ge=0, le=10)
    announce_api_cost: bool = True
    warning_cooldown_seconds: float = Field(default=0, ge=0)
    mode2: MonitoringSettings
    mode3: MonitoringSettings

    @classmethod
    def load(cls, path: Path):
        return cls.model_validate(yaml.safe_load(path.read_text(encoding="utf-8-sig")))

    def profile(self, mode: int) -> ModeSettings:
        if mode == 1:
            return ModeSettings(1, 0.5, 0, 20)
        monitoring = self.mode2 if mode == 2 else self.mode3
        default_fps, max_result_age = (2 / 3, 15) if mode == 2 else (2, 8)
        if monitoring.capture_fps is not None:
            frame_interval = 1 / monitoring.capture_fps
        elif monitoring.window_seconds is not None:
            frame_interval = monitoring.window_seconds / (monitoring.frames - 1)
        else:
            frame_interval = 1 / default_fps
        return ModeSettings(monitoring.frames, frame_interval, monitoring.inference_interval_seconds,
                            max_result_age, self.warning_cooldown_seconds)
