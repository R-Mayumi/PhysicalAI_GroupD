"""同じMCPセッション内の発話を直列化。ロック未設定時は従来どおり。"""
import asyncio
from contextlib import asynccontextmanager
import os
import time


@asynccontextmanager
async def audio_slot(expires_at=None, keep_waiting=None):
    path = os.environ.get('GO2_AUDIO_LOCK')
    if not path:
        yield True
        return
    import fcntl
    acquired = False
    with open(path, 'a+b') as lock:
        try:
            while True:
                if (expires_at is not None and time.monotonic() >= expires_at) or (keep_waiting and not keep_waiting()):
                    yield False
                    return
                try:
                    fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    acquired = True
                    break
                except BlockingIOError:
                    await asyncio.sleep(.05)
            yield True
        finally:
            if acquired:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
