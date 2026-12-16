"""Optional, nonblocking events for the local Go2 presentation dashboard."""

import json
import os
import socket


def publish(kind, *, socket_path=None, **fields):
    address = socket_path or os.environ.get("GO2_PRESENTATION_SOCKET")
    if not address:
        return
    try:
        data = json.dumps({"kind": kind, **fields}, ensure_ascii=False, allow_nan=False).encode("utf-8")
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as channel:
            channel.setblocking(False)
            channel.sendto(data, address)
    except (OSError, ValueError, TypeError):
        # The dashboard may be closed or busy. Robot operations continue independently.
        pass
