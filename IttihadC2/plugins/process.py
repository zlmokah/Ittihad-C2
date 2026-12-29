import os, subprocess

NAME = "process"
_HIDE = 0x08000000


def ps(args):
    try:
        p = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, timeout=20, creationflags=_HIDE)
        return p.stdout.decode("utf-8", "replace")
    except Exception as e:
        return f"[!] {e}"


def kill(args):
    if not args:
        return "[!] usage: kill <pid>"
    try:
        pid = int(args[0])
        r = subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, timeout=15, creationflags=_HIDE)
        if r.returncode == 0:
            return f"[+] killed {pid}"
        msg = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
        return f"[!] failed to kill {pid}: {msg or 'not found'}"
    except Exception as e:
        return f"[!] {e}"


def killname(args):
    if not args:
        return "[!] usage: killname <image.exe>"
    name = args[0]
    if not name.lower().endswith(".exe"):
        name += ".exe"
    try:
        r = subprocess.run(["taskkill", "/F", "/IM", name], capture_output=True, timeout=15, creationflags=_HIDE)
        if r.returncode == 0:
            return f"[+] killed {name}"
        msg = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
        return f"[!] failed to kill {name}: {msg or 'not found'}"
    except Exception as e:
        return f"[!] {e}"


def start(args):
    cmdline = os.path.expandvars(" ".join(args or []).strip())
    if not cmdline:
        return "[!] usage: start <program> [args]"
    try:
        subprocess.Popen(cmdline, creationflags=_HIDE, close_fds=True)
        return f"[+] started {cmdline}"
    except Exception as e:
        return f"[!] {e}"


def netstat(args=None):
    try:
        p = subprocess.run(["netstat", "-ano"], capture_output=True, timeout=20, creationflags=_HIDE)
        return p.stdout.decode("utf-8", "replace")
    except Exception as e:
        return f"[!] {e}"


def env(args):
    return "\n".join(f"{k}={v}" for k, v in sorted(os.environ.items()))


COMMANDS = {"ps": ps, "kill": kill, "killname": killname, "start": start, "netstat": netstat, "env": env}
