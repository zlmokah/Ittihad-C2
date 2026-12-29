import os
from core.proto import b64, unb64

NAME = "transfer"
MAX_DOWNLOAD = 48 * 1024 * 1024

def download(args):
    if not args:
        return {"error": "usage: download <path>"}
    path = os.path.expandvars(args[0])
    if not os.path.isfile(path):
        return {"error": f"missing: {path}"}
    try:
        size = os.path.getsize(path)
        if size > MAX_DOWNLOAD:
            return {"error": f"file too large ({size} bytes, max {MAX_DOWNLOAD})"}
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        return {"error": str(e)}
    return {"name": os.path.basename(path), "size": len(data), "data": b64(data)}

def upload(args):
    if len(args) < 2:
        return {"error": "usage: upload <dest> <b64data>"}
    try:
        dest = os.path.expandvars(args[0])
        raw = unb64(args[1])
        os.makedirs(os.path.dirname(os.path.abspath(dest)) or ".", exist_ok=True)
        with open(dest, "wb") as f:
            f.write(raw)
        return {"ok": True, "path": os.path.abspath(dest), "size": len(raw)}
    except Exception as e:
        return {"error": str(e)}

COMMANDS = {"download": download, "upload": upload}
