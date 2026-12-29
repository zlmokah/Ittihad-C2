import os, ctypes, subprocess, threading, time, webbrowser

NAME = "control"
_HIDE = 0x08000000


def _run(args):
    subprocess.Popen(args, creationflags=_HIDE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def shutdown(args=None):
    _run(["shutdown", "/s", "/t", "0", "/f"])
    return "[+] shutdown issued"


def restart(args=None):
    _run(["shutdown", "/r", "/t", "0", "/f"])
    return "[+] restart issued"


def logoff(args=None):
    _run(["shutdown", "/l", "/f"])
    return "[+] logoff issued"


def lock(args=None):
    try:
        ctypes.windll.user32.LockWorkStation()
        return "[+] workstation locked"
    except Exception as e:
        return f"[!] {e}"


def sleep(args=None):
    _run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
    return "[+] sleep issued"


def _monitor(flag):
    try:
        ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, flag)
        return True
    except Exception:
        return False


def monoff(args=None):
    return "[+] monitor off" if _monitor(2) else "[!] failed"


def monon(args=None):
    return "[+] monitor on" if _monitor(-1) else "[!] failed"


def _key(vk, n=1):
    user32 = ctypes.windll.user32
    for _ in range(n):
        user32.keybd_event(vk, 0, 0, 0)
        user32.keybd_event(vk, 0, 2, 0)
        time.sleep(0.03)


def volup(args=None):
    n = int(args[0]) if args and str(args[0]).isdigit() else 5
    _key(0xAF, min(n, 50))
    return f"[+] volume up x{min(n, 50)}"


def voldown(args=None):
    n = int(args[0]) if args and str(args[0]).isdigit() else 5
    _key(0xAE, min(n, 50))
    return f"[+] volume down x{min(n, 50)}"


def mute(args=None):
    _key(0xAD)
    return "[+] mute toggled"


def msgbox(args=None):
    text = " ".join(args) if args else "hello"
    title = "System"
    if "|" in text:
        title, text = text.split("|", 1)

    def show():
        try:
            ctypes.windll.user32.MessageBoxW(0, text, title, 0x40)
        except Exception:
            pass

    threading.Thread(target=show, daemon=True).start()
    return f"[+] msgbox: {text[:60]}"


def openurl(args=None):
    url = " ".join(args).strip() if args else "https://www.google.com"
    try:
        webbrowser.open(url)
        return f"[+] opened {url}"
    except Exception as e:
        return f"[!] {e}"


def wallpaper(args=None):
    path = " ".join(args).strip() if args else ""
    if not os.path.isfile(path):
        return "[!] usage: wallpaper <image path>"
    try:
        ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 3)
        return f"[+] wallpaper set: {path}"
    except Exception as e:
        return f"[!] {e}"


def webcamsize(args=None):
    return "[~] use webcam"


COMMANDS = {
    "shutdown": shutdown, "restart": restart, "logoff": logoff, "lock": lock, "sleep": sleep,
    "monoff": monoff, "monon": monon, "volup": volup, "voldown": voldown, "mute": mute,
    "msgbox": msgbox, "openurl": openurl, "wallpaper": wallpaper,
}
