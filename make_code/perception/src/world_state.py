"""VLMのツール引数と、モードをまたいで保持する環境状態。"""

from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


ShortText = Annotated[str, StringConstraints(min_length=1, max_length=160, pattern=r"^[^\x00-\x1f\x7f]+$")]
Key = Annotated[str, StringConstraints(min_length=1, max_length=64, pattern=r"^[a-z0-9_]+$")]
Severity = Literal["caution", "urgent"]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class Hazard(StrictModel):
    key: Key
    severity: Severity
    evidence: ShortText = Field(description="画像で確認した事実。方向が分かる場合は含める")


class Scene(StrictModel):
    summary: ShortText = Field(description="最新画像で確認した環境の短い要約")
    hazards: list[Hazard] = Field(max_length=6)


class Speak(StrictModel):
    kind: Literal["description", "warning"] = Field(description="危険候補の警告はwarning、通常の環境説明はdescription")
    text: ShortText = Field(description="毎回読み上げる短い日本語。画像で確認した状況を伝える")
    hazard_key: str = Field(max_length=64, pattern=r"^[a-z0-9_]*$", description="警告対象のkey。説明の場合は空文字列")


class Event(StrictModel):
    key: Key
    summary: ShortText


class WorldState:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock():
            if self.path.exists():
                state = self._read()
                if "scene" in state:
                    self._write(self._convert_scene(state["observed_at"], state["scene"]))
            else:
                self._write(self._initial_state())

    @contextmanager
    def _lock(self):
        # JSON自体は書き込み時に置き換えるため、共有ロックには別のファイルを使う。
        with self.path.with_suffix(".lock").open("a+b") as lock:
            if os.name == "nt":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            yield  # ファイルを閉じるとロックが解除される。

    def _initial_state(self) -> dict:
        state = {"observed_at": None, "summary": "", "hazards": []}
        legacy = self.path.with_suffix(".sqlite3")
        if not legacy.is_file():
            return state

        import sqlite3

        try:
            with closing(sqlite3.connect(f"{legacy.resolve().as_uri()}?mode=ro", uri=True)) as db:
                row = db.execute("SELECT observed_at, data FROM scene WHERE id = 1").fetchone()
                return self._convert_scene(row[0] or None, json.loads(row[1])) if row is not None else state
        except sqlite3.Error as exc:
            raise OSError(f"以前のWorld Stateを読み込めませんでした。{legacy}") from exc

    @staticmethod
    def _convert_scene(observed_at: str | None, scene: dict) -> dict:
        positions = {"left": "左側", "center": "正面", "right": "右側"}
        objects = [f"{positions.get(item['position'], '')}{item['kind']}" for item in scene["objects"]]
        hazards = []
        for item in scene["hazards"]:
            direction = positions.get(item["position"])
            evidence = f"{direction}。{item['evidence']}" if direction else item["evidence"]
            hazards.append({"key": item["key"], "severity": item["severity"], "evidence": evidence[:160]})
        return {"observed_at": observed_at, "summary": "。".join(scene["features"] + objects)[:160], "hazards": hazards}

    def _read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, state: dict) -> None:
        temporary = NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False)
        try:
            with temporary:
                json.dump(state, temporary, ensure_ascii=False, indent=2)
                temporary.write("\n")
            os.replace(temporary.name, self.path)
        finally:
            Path(temporary.name).unlink(missing_ok=True)

    def update_scene(self, scene: Scene, observed_at: str) -> bool:
        with self._lock():
            state = self._read()
            if state["observed_at"] is not None and observed_at <= state["observed_at"]:
                return False
            self._write({"observed_at": observed_at, **scene.model_dump()})
        return True

    def snapshot(self) -> dict:
        with self._lock():
            return self._read()
