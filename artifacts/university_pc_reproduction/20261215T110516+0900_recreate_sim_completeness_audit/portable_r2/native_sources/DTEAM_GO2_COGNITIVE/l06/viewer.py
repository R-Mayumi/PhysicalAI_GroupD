"""Save the pixels from the actual MuJoCo X11 window as a PNG."""
import ctypes as c
from ctypes import util
import re
import struct
import subprocess
import zlib

class Image(c.Structure):
    _fields_ = [(name, c.c_int) for name in ("width", "height", "xoffset", "format")] + [
        ("data", c.c_void_p),
        *[(name, c.c_int) for name in ("byte_order", "bitmap_unit", "bitmap_bit_order",
                                      "bitmap_pad", "depth", "bytes_per_line", "bits_per_pixel")],
        *[(name, c.c_ulong) for name in ("red_mask", "green_mask", "blue_mask")],
    ]

def capture(path):
    tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True, timeout=4)
    windows = [line for line in tree.splitlines() if re.search(r'"MuJoCo\b', line, re.I) and 'mutter-x11-frames' not in line]
    if len(windows) != 1:
        raise RuntimeError(f"MuJoCo X11 windows: {windows}")
    win = int(windows[0].split()[0], 16)
    width, height = map(int, re.search(r"\b(\d+)x(\d+)\+", windows[0]).groups())
    x = c.CDLL(util.find_library("X11"))
    x.XOpenDisplay.argtypes = [c.c_char_p]
    x.XOpenDisplay.restype = c.c_void_p
    x.XGetImage.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_int, c.c_uint, c.c_uint, c.c_ulong, c.c_int]
    x.XGetImage.restype = c.POINTER(Image)
    x.XDestroyImage.argtypes = [c.POINTER(Image)]
    x.XCloseDisplay.argtypes = [c.c_void_p]
    display = x.XOpenDisplay(None)
    if not display:
        raise RuntimeError("No X11 display")
    try:
        image = x.XGetImage(display, win, 0, 0, width, height, c.c_ulong(-1), 2)
        if not image:
            raise RuntimeError("XGetImage returned null")
        try:
            i = image.contents
            if (i.bits_per_pixel, i.byte_order, i.red_mask, i.green_mask, i.blue_mask) != (
                    32, 0, 0xff0000, 0xff00, 0xff):
                raise RuntimeError("Unsupported X11 pixel format")
            pixels = c.string_at(i.data, height * i.bytes_per_line)
            scanlines = bytearray()
            for offset in range(0, len(pixels), i.bytes_per_line):
                line = pixels[offset:offset + width * 4]
                rgb = bytearray(width * 3)
                rgb[0::3], rgb[1::3], rgb[2::3] = line[2::4], line[1::4], line[0::4]
                scanlines.extend(b'\0' + rgb)
            def chunk(name, data):
                return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
            path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                             + chunk(b"IDAT", zlib.compress(scanlines)) + chunk(b"IEND", b""))
        finally:
            x.XDestroyImage(image)
    finally:
        x.XCloseDisplay(display)
    return {"window": windows[0].strip(), "image": path.name, "width": width, "height": height}
