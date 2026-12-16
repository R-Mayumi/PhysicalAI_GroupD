"""Capture loopback frames with Linux AF_PACKET; no frame is transmitted."""
import signal
import socket
import struct
import sys
import time

running = True
def stop(signum, frame):
    global running
    running = False
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)
snaplen = 512
count = 0
with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as wire, open(sys.argv[1], "xb") as out:
    wire.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
    try:
        wire.setsockopt(socket.SOL_SOCKET, 33, 4 * 1024 * 1024)  # Linux SO_RCVBUFFORCE
    except PermissionError:
        pass
    size = wire.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
    print(f"capture_buffer={size}", flush=True)
    wire.bind(("lo", 0))
    wire.settimeout(0.1)
    out.write(struct.pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, snaplen, 1))
    print("listening on lo", flush=True)
    while running:
        try:
            packet, address = wire.recvfrom(65536)
        except TimeoutError:
            continue
        if address[2] == socket.PACKET_OUTGOING:
            continue
        seconds, nanoseconds = divmod(time.time_ns(), 1_000_000_000)
        captured = packet[:snaplen]
        out.write(struct.pack("<IIII", seconds, nanoseconds // 1000, len(captured), len(packet)))
        out.write(captured)
        count += 1
    packets, drops = struct.unpack("II", wire.getsockopt(263, 6, 8))
    print(f"frames_saved={count} kernel_packets={packets} kernel_drops={drops}", flush=True)
