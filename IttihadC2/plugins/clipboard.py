import ctypes

NAME = "clipboard"
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

k32 = ctypes.windll.kernel32
u32 = ctypes.windll.user32
k32.GlobalAlloc.restype = ctypes.c_void_p
k32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
k32.GlobalLock.restype = ctypes.c_void_p
k32.GlobalLock.argtypes = [ctypes.c_void_p]
k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
u32.GetClipboardData.restype = ctypes.c_void_p
u32.GetClipboardData.argtypes = [ctypes.c_uint]
u32.SetClipboardData.restype = ctypes.c_void_p
u32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]

def get(args=None):
    try:
        if not u32.OpenClipboard(None):
            return "[!] clipboard busy"
        try:
            h = u32.GetClipboardData(CF_UNICODETEXT)
            if not h:
                return "[~] empty"
            p = k32.GlobalLock(h)
            if not p:
                return "[!] lock failed"
            try:
                return ctypes.wstring_at(p)
            finally:
                k32.GlobalUnlock(h)
        finally:
            u32.CloseClipboard()
    except Exception as e:
        return f"[!] {e}"

COMMANDS = {"clipget": get}
