import ctypes, ctypes.wintypes as wt, struct, os, time
from core.proto import b64

NAME = "screenshot"


def _pil(quality=100):
    from PIL import ImageGrab
    import io
    img = ImageGrab.grab(all_screens=True)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return "jpg", buf.getvalue()


def _gdi():
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass
    x = user32.GetSystemMetrics(76)
    y = user32.GetSystemMetrics(77)
    w = user32.GetSystemMetrics(78)
    h = user32.GetSystemMetrics(79)
    if w <= 0 or h <= 0:
        raise RuntimeError("no screen metrics")
    hdc = user32.GetDC(0)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    old = gdi32.SelectObject(mem, bmp)
    SRCCOPY = 0x00CC0020
    CAPTUREBLT = 0x40000000
    gdi32.BitBlt(mem, 0, 0, w, h, hdc, x, y, SRCCOPY | CAPTUREBLT)

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                    ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                    ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                    ("biClrImportant", wt.DWORD)]

    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.biWidth = w
    bi.biHeight = -h
    bi.biPlanes = 1
    bi.biBitCount = 32
    bi.biCompression = 0
    gdi32.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
                                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
    size = w * h * 4
    buf = ctypes.create_string_buffer(size)
    gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
    gdi32.SelectObject(mem, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(0, hdc)
    pixels = buf.raw
    # BGRA -> BGR bottom-up for classic BMP
    row = w * 4
    rows = []
    for r in range(h - 1, -1, -1):
        line = pixels[r * row:(r + 1) * row]
        bgr = bytearray(w * 3)
        bgr[0::3] = line[0::4]
        bgr[1::3] = line[1::4]
        bgr[2::3] = line[2::4]
        rows.append(bytes(bgr))
    body = b"".join(rows)
    pad = (-w * 3) % 4
    if pad:
        body = b"".join(r + b"\x00" * pad for r in [bytes(body[i:i + w * 3]) for i in range(0, len(body), w * 3)])
    hdr = struct.pack("<2sIHHI", b"BM", 14 + 40 + len(body), 0, 0, 14 + 40)
    dib = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(body), 0, 0, 0, 0)
    return "bmp", hdr + dib + body


def run(args=None):
    quality = 100
    if args:
        try:
            quality = max(10, min(100, int(args[0])))
        except Exception:
            pass
    try:
        fmt, raw = _pil(quality)
        return {"ok": True, "format": fmt, "data": b64(raw), "size": len(raw)}
    except Exception:
        pass
    try:
        fmt, raw = _gdi()
        return {"ok": True, "format": fmt, "data": b64(raw), "size": len(raw)}
    except Exception as e:
        return {"ok": False, "error": str(e)}
