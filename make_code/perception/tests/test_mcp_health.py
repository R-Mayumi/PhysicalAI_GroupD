"""MCP併用時の認識更新通知だけを検査。元の認識・通知テストは変更しない。"""
import asyncio
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import AsyncMock

from make_code.perception.src import perception_runtime as app
from make_code.perception.src.perception_settings import ModeSettings
from make_code.perception.src.vlm import Frame, InferenceError
from make_code.perception.src.world_state import WorldState


def valid_scene():
    return [{'type':'function','function':{'name':'update_world_state','arguments':json.dumps({'summary':'前方の通路','hazards':[]},ensure_ascii=False)}}]


class HealthTests(unittest.IsolatedAsyncioTestCase):
    async def test_valid_recognition_publishes_process_identity_and_expiry(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            marker=root/'status.json'
            await app.run_session(3, ModeSettings(2,.001,0,5),lambda:b'JPEG',AsyncMock(return_value=valid_scene()),
                                  AsyncMock(),WorldState(root/'world.json'),app.Journal(root/'logs',3),
                                  max_inferences=1,status_file=marker)
            result=json.loads(marker.read_text())
            self.assertEqual(result['pid'],os.getpid())
            self.assertGreater(result['expires_at'],result['ready_at'])
            self.assertFalse(marker.with_name('status.json.tmp').exists())

    async def test_invalid_recognition_never_publishes_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);marker=root/'status.json'
            with self.assertRaises(InferenceError):
                await app.run_session(3,ModeSettings(2,.001,0,5),lambda:b'JPEG',AsyncMock(return_value=[]),
                                      AsyncMock(),WorldState(root/'world.json'),app.Journal(root/'logs',3),
                                      max_inferences=1,status_file=marker)
            self.assertFalse(marker.exists())

    async def test_old_inference_result_never_publishes_ready(self):
        async def slow(*args):
            await asyncio.sleep(.025)
            return valid_scene()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);marker=root/'status.json'
            with self.assertRaises(InferenceError):
                await app.run_session(3,ModeSettings(2,.001,0,.005),lambda:b'JPEG',slow,
                                      AsyncMock(),WorldState(root/'world.json'),app.Journal(root/'logs',3),
                                      max_inferences=1,status_file=marker)
            self.assertFalse(marker.exists())
