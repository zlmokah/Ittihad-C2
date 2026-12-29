import os, shutil, glob, hashlib, time

NAME = "files"
_STATE = {"cwd": os.getcwd()}


def _abs(p):
    return os.path.abspath(os.path.join(_STATE["cwd"], os.path.expandvars(p)))


def ls(args):
    target = _abs(args[0]) if args else _STATE["cwd"]
    try:
        rows = []
        for name in sorted(os.listdir(target)):
            full = os.path.join(target, name)
            try:
                st = os.stat(full)
                kind = "DIR " if os.path.isdir(full) else "FILE"
                mt = time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime))
                rows.append(f"{kind} {st.st_size:>12}  {mt}  {name}")
            except OSError:
                rows.append(f"???? {'?':>12}  ????  {name}")
        return f"{target}\n" + "\n".join(rows)
    except Exception as e:
        return f"[!] {e}"


def cd(args):
    if not args:
        return _STATE["cwd"]
    target = _abs(args[0])
    if os.path.isdir(target):
        _STATE["cwd"] = target
        return f"[+] cwd: {target}"
    return f"[!] not a dir: {target}"


def pwd(args):
    return _STATE["cwd"]


def mkdir(args):
    if not args:
        return "[!] usage: mkdir <path>"
    try:
        os.makedirs(_abs(args[0]), exist_ok=True)
        return f"[+] created {_abs(args[0])}"
    except Exception as e:
        return f"[!] {e}"


def rm(args):
    if not args:
        return "[!] usage: rm <path>"
    target = _abs(args[0])
    try:
        if os.path.isdir(target):
            shutil.rmtree(target)
        else:
            os.remove(target)
        return f"[+] removed {target}"
    except Exception as e:
        return f"[!] {e}"


def cat(args):
    if not args:
        return "[!] usage: cat <file>"
    try:
        with open(_abs(args[0]), "rb") as f:
            data = f.read(300_000)
        return data.decode("utf-8", "replace")
    except Exception as e:
        return f"[!] {e}"


def find(args):
    pat = args[0] if args else "*"
    base = _abs(args[1]) if len(args) > 1 else _STATE["cwd"]
    try:
        hits = glob.glob(os.path.join(base, "**", pat), recursive=True)
        return "\n".join(hits[:800]) or "[~] nothing"
    except Exception as e:
        return f"[!] {e}"


def hsh(args):
    if not args:
        return "[!] usage: hash <file>"
    p = _abs(args[0])
    try:
        h256 = hashlib.sha256()
        hmd5 = hashlib.md5()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h256.update(chunk)
                hmd5.update(chunk)
        return f"{p}\nmd5    {hmd5.hexdigest()}\nsha256 {h256.hexdigest()}\nsize   {os.path.getsize(p)}"
    except Exception as e:
        return f"[!] {e}"


def cp(args):
    if len(args) < 2:
        return "[!] usage: cp <src> <dst>"
    src, dst = _abs(args[0]), _abs(args[1])
    try:
        if os.path.isdir(src):
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst)
        return f"[+] copied {src} -> {dst}"
    except Exception as e:
        return f"[!] {e}"


def mv(args):
    if len(args) < 2:
        return "[!] usage: mv <src> <dst>"
    src, dst = _abs(args[0]), _abs(args[1])
    try:
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        shutil.move(src, dst)
        return f"[+] moved {src} -> {dst}"
    except Exception as e:
        return f"[!] {e}"


def drives(args=None):
    try:
        mask = __import__("ctypes").windll.kernel32.GetLogicalDrives()
        out = []
        for i in range(26):
            if mask & (1 << i):
                r = chr(65 + i) + ":\\"
                try:
                    u = shutil.disk_usage(r)
                    out.append(f"{r} total={u.total // (1024 ** 3)}G free={u.free // (1024 ** 3)}G")
                except Exception:
                    out.append(r)
        return "\n".join(out)
    except Exception as e:
        return f"[!] {e}"


COMMANDS = {"ls": ls, "cd": cd, "pwd": pwd, "mkdir": mkdir, "rm": rm, "cat": cat,
            "find": find, "hash": hsh, "cp": cp, "mv": mv, "drives": drives}
