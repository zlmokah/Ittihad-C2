import subprocess

NAME = "shell"
_HIDE = 0x08000000


def run(args):
    cmd = " ".join(args).strip()
    if not cmd:
        return "[!] usage: shell <command>"
    try:
        p = subprocess.run(
            ["cmd.exe", "/c", cmd],
            capture_output=True, timeout=90, creationflags=_HIDE,
        )
        out = p.stdout + p.stderr
        return out.decode("utf-8", "ignore") or f"[exit {p.returncode}]"
    except subprocess.TimeoutExpired:
        return "[!] timeout"
    except Exception as e:
        return f"[!] {e}"


COMMANDS = {"shell": run}
