import ctypes as C, json, sys, time, pathlib
X=C.CDLL("libX11.so.6")
T=C.CDLL("libXtst.so.6")
D=C.c_void_p
def signature(lib,name,result,args):
    function=getattr(lib,name)
    function.restype=result
    function.argtypes=args
    return function
display=signature(X,"XOpenDisplay",D,[C.c_char_p])(None)
assert display
focus=signature(X,"XSetInputFocus",C.c_int,[D,C.c_ulong,C.c_int,C.c_ulong])
sync=signature(X,"XSync",C.c_int,[D,C.c_int])
keysym=signature(X,"XStringToKeysym",C.c_ulong,[C.c_char_p])
keycode=signature(X,"XKeysymToKeycode",C.c_uint,[D,C.c_ulong])
event=signature(T,"XTestFakeKeyEvent",C.c_int,[D,C.c_uint,C.c_int,C.c_ulong])
window=int(sys.argv[1],16)
signature(X,"XRaiseWindow",C.c_int,[D,C.c_ulong])(display,window)
focus(display,window,1,0)
sync(display,0)
def stroke(key,duration=.1):
    code=keycode(display,keysym(key.encode()))
    assert code
    event(display,code,1,0); sync(display,0)
    time.sleep(duration)
    event(display,code,0,0); sync(display,0)
    print(json.dumps(dict(key=key,seconds=duration,monotonic=time.monotonic())),flush=True)
def capture(name):
    import struct,zlib
    width,height=600,725
    get=signature(X,"XGetImage",D,[D,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int])
    image=get(display,window,0,0,width,height,-1,2)
    if not image:
        raise OSError("XGetImage failed")
    class XImage(C.Structure):
        _fields_=[("width",C.c_int),("height",C.c_int),("xoffset",C.c_int),("format",C.c_int),("data",D),("byte_order",C.c_int),("bitmap_unit",C.c_int),("bitmap_bit_order",C.c_int),("bitmap_pad",C.c_int),("depth",C.c_int),("bytes_per_line",C.c_int),("bits_per_pixel",C.c_int)]
    meta=C.cast(image,C.POINTER(XImage)).contents
    assert meta.bits_per_pixel==32
    pixels=C.string_at(meta.data,meta.bytes_per_line*height)
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    rows=bytearray()
    for y in range(height):
        row=pixels[y*meta.bytes_per_line:y*meta.bytes_per_line+width*4]
        colors=bytearray(width*3)
        for i, j in enumerate((2,1,0)):
            colors[i::3]=row[j::4]
        rows.extend(b"\x00"+colors)
    pathlib.Path("evidence",name).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(rows))+chunk(b"IEND",b""))
    signature(X,"XDestroyImage",C.c_int,[D])(image)
def picture(name):
    try:
        capture(name)
    except (TypeError,OSError) as exc:
        print(str(exc),flush=True)
picture("owner-near.png")
stroke("Right",2.6)
time.sleep(7.0)
picture("owner-far.png")
