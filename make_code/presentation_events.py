"""Optional, nonblocking events for the local Go2 presentation dashboard."""

import json
import os
import socket


def publish(kind, **fields):
    address = os.environ.get("GO2_PRESENTATION_SOCKET")
    if not address:
        return
    data = json.dumps({"kind": kind, **fields}, ensure_ascii=False).encode("utf-8")
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as channel:
            channel.setblocking(False)
            channel.sendto(data, address)
    except OSError:
        # The dashboard may be closed or busy. Robot operations continue independently.
        pass
