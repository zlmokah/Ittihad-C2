import os, sys, platform, socket, getpass, uuid, time, shutil, ctypes, ctypes.wintypes as wt, winreg

NAME = "sysinfo"


def _local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "0.0.0.0"
    finally:
        s.close()


def _cpu_name():
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except Exception:
        return platform.processor() or "?"


def _gpu():
    try:
        import subprocess
        out = subprocess.run(["powershell", "-NoP", "-Command",
                              "(Get-CimInstance Win32_VideoController).Name -join ', '"],
                             capture_output=True, timeout=20, creationflags=0x08000000).stdout.decode("utf-8", "replace").strip()
        return out or "?"
    except Exception:
        return "?"


def _screens():
    try:
        u = ctypes.windll.user32
        u.SetProcessDPIAware()
        return f"{u.GetSystemMetrics(0)}x{u.GetSystemMetrics(1)}"
    except Exception:
        return "?"


def _battery():
    try:
        class SP(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte), ("Reserved", ctypes.c_ubyte)]
        sp = SP()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(sp)):
            if sp.BatteryLifePercent > 100:
                return "no battery (desktop)"
            return f"{sp.BatteryLifePercent}% ({'AC' if sp.ACLineStatus else 'battery'})"
    except Exception:
        pass
    return "?"


def _disks():
    out = []
    try:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            if mask & (1 << i):
                root = chr(65 + i) + ":\\"
                try:
                    t, u, f = shutil.disk_usage(root)
                    out.append(f"{root} {t // (1024 ** 3)}G/{u // (1024 ** 3)}G used")
                except Exception:
                    pass
    except Exception:
        pass
    return "; ".join(out) or "?"


def _mem_mb():
    try:
        class MS(ctypes.Structure):
            _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD),
                        ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
                        ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
                        ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
                        ("ullAvailExtendedVirtual", ctypes.c_uint64)]
        ms = MS()
        ms.dwLength = ctypes.sizeof(MS)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return ms.ullTotalPhys // (1024 * 1024)
    except Exception:
        pass
    try:
        import psutil
        return psutil.virtual_memory().total // (1024 * 1024)
    except Exception:
        return "?"


def _uptime_s():
    try:
        ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_uint64
        return int(ctypes.windll.kernel32.GetTickCount64() // 1000)
    except Exception:
        pass
    try:
        import psutil
        return int(time.time() - psutil.boot_time())
    except Exception:
        return "?"


class _IP_ADDR_STRING(ctypes.Structure):
    pass


_IP_ADDR_STRING._fields_ = [
    ("Next", ctypes.POINTER(_IP_ADDR_STRING)),
    ("IpAddress", ctypes.c_char * 16),
    ("IpMask", ctypes.c_char * 16),
    ("Context", wt.DWORD),
]


class _IP_ADAPTER_INFO(ctypes.Structure):
    pass


_IP_ADAPTER_INFO._fields_ = [
    ("Next", ctypes.POINTER(_IP_ADAPTER_INFO)),
    ("ComboIndex", wt.DWORD),
    ("AdapterName", ctypes.c_char * 260),
    ("Description", ctypes.c_char * 132),
    ("AddressLength", wt.UINT),
    ("Address", ctypes.c_ubyte * 8),
    ("Index", wt.DWORD),
    ("Type", wt.UINT),
    ("DhcpEnabled", wt.UINT),
    ("CurrentIpAddress", ctypes.POINTER(_IP_ADDR_STRING)),
    ("IpAddressList", _IP_ADDR_STRING),
    ("GatewayList", _IP_ADDR_STRING),
    ("DhcpServer", _IP_ADDR_STRING),
    ("HaveWins", wt.BOOL),
    ("PrimaryWinsServer", _IP_ADDR_STRING),
    ("SecondaryWinsServer", _IP_ADDR_STRING),
    ("LeaseObtained", ctypes.c_longlong),
    ("LeaseExpires", ctypes.c_longlong),
]


def _macs():
    active, other = [], []
    try:
        iphlp = ctypes.windll.iphlpapi
        iphlp.GetAdaptersInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.ULONG)]
        iphlp.GetAdaptersInfo.restype = wt.DWORD
        size = wt.ULONG(0)
        iphlp.GetAdaptersInfo(None, ctypes.byref(size))
        if size.value:
            buf = ctypes.create_string_buffer(size.value)
            if iphlp.GetAdaptersInfo(ctypes.cast(buf, ctypes.c_void_p), ctypes.byref(size)) == 0:
                ptr = ctypes.cast(buf, ctypes.POINTER(_IP_ADAPTER_INFO))
                while ptr:
                    a = ptr.contents
                    if 1 <= a.AddressLength <= 8:
                        mac = "-".join(f"{b:02X}" for b in a.Address[:a.AddressLength])
                        ip = (a.IpAddressList.IpAddress or b"").decode("ascii", "ignore").strip()
                        has_ip = bool(ip) and ip != "0.0.0.0"
                        if mac not in active and mac not in other:
                            (active if has_ip else other).append(mac)
                    ptr = a.Next
    except Exception:
        pass
    out = active + other
    if not out:
        try:
            node = uuid.getnode()
            if not (node >> 40) & 1:
                out.append("-".join(f"{(node >> s) & 0xff:02X}" for s in (40, 32, 24, 16, 8, 0)))
        except Exception:
            pass
    return out


def mac(args=None):
    macs = _macs()
    return {"ok": bool(macs), "output": "\n".join(macs) if macs else "no MAC address found"}


def run(args):
    mem = _mem_mb()
    boot = _uptime_s()
    return {
        "hostname": socket.gethostname(),
        "user": getpass.getuser(),
        "domain": os.environ.get("USERDOMAIN", "?"),
        "os": platform.platform(),
        "arch": platform.architecture()[0],
        "cpu": _cpu_name(),
        "cores": os.cpu_count(),
        "gpu": _gpu(),
        "screen": _screens(),
        "battery": _battery(),
        "disks": _disks(),
        "python": sys.version.split()[0],
        "pid": os.getpid(),
        "cwd": os.getcwd(),
        "ip": _local_ip(),
        "mac": ":".join(f"{x:02x}" for x in uuid.getnode().to_bytes(6, "big")),
        "ram_mb": mem,
        "uptime_s": boot,
        "admin": bool(ctypes.windll.shell32.IsUserAnAdmin()),
    }


COMMANDS = {"sysinfo": run, "mac": mac}
