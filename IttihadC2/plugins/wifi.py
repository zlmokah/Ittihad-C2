import subprocess, re

NAME = "wifi"
_HIDE = 0x08000000


def profiles(args=None):
    try:
        p = subprocess.run(["netsh", "wlan", "show", "profiles"], capture_output=True, timeout=20, creationflags=_HIDE)
        return p.stdout.decode("utf-8", "replace")
    except Exception as e:
        return f"[!] {e}"


def _key_for(ssid):
    try:
        p = subprocess.run(["netsh", "wlan", "show", "profile", f"name={ssid}", "key=clear"],
                           capture_output=True, timeout=20, creationflags=_HIDE)
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            if "Key Content" in line or "محتوى المفتاح" in line:
                return line.split(":", 1)[1].strip() or "(empty)"
        return "(none)"
    except Exception:
        return "(error)"


def _all_names():
    try:
        p = subprocess.run(["netsh", "wlan", "show", "profiles"], capture_output=True, timeout=20, creationflags=_HIDE)
        names = []
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            if ":" in line and ("Profile" in line or "الملف" in line):
                nm = line.split(":", 1)[1].strip()
                if nm and nm not in names:
                    names.append(nm)
        return names
    except Exception:
        return []


def dump(args):
    if args:
        ssid = " ".join(args)
        return f"{ssid} : {_key_for(ssid)}"
    rows = []
    for nm in _all_names():
        rows.append(f"{nm} : {_key_for(nm)}")
    return "\n".join(rows) or "[~] no wifi profiles"


def interfaces(args=None):
    try:
        p = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, timeout=20, creationflags=_HIDE)
        return p.stdout.decode("utf-8", "replace")
    except Exception as e:
        return f"[!] {e}"


COMMANDS = {"wifi": profiles, "wifipw": dump, "wifiscan": interfaces}
