import subprocess, base64

NAME = "powershell"
_HIDE = 0x08000000


def run(args):
    script = " ".join(args).strip()
    if not script:
        return "[!] usage: psh <script>"
    try:
        wrapped = "$ProgressPreference='SilentlyContinue'; " + script
        enc = base64.b64encode(wrapped.encode("utf-16le")).decode()
        p = subprocess.run(
            ["powershell", "-NoP", "-NonI", "-Exec", "Bypass", "-EncodedCommand", enc],
            capture_output=True, timeout=120, creationflags=_HIDE,
        )
        text = (p.stdout + p.stderr).decode("utf-8", "ignore")
        if "#< CLIXML" in text:
            text = text.split("#< CLIXML", 1)[0].rstrip()
        return text or f"[exit {p.returncode}]"
    except subprocess.TimeoutExpired:
        return "[!] timeout"
    except Exception as e:
        return f"[!] {e}"


COMMANDS = {"psh": run}
