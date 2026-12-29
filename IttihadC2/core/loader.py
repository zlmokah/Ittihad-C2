import sys, importlib, pkgutil

PLUGIN_MODULES = [
    "sysinfo", "shell", "files", "transfer", "screenshot", "keylogger",
    "persistence", "process", "clipboard", "webcam", "powershell", "wifi",
    "security", "uac", "stealer", "grabber", "control", "evasion", "audio",
    "client_settings", "malicious", "chat",
]


def _register(mod, registry):
    cmds = getattr(mod, "COMMANDS", None)
    name = getattr(mod, "NAME", mod.__name__.rsplit(".", 1)[-1])
    if cmds:
        for c, fn in cmds.items():
            registry[c] = (name, fn)
    elif hasattr(mod, "run"):
        registry[name] = (name, mod.run)


def load_plugins(pkg_name="plugins"):
    registry = {}
    if getattr(sys, "frozen", False):
        for name in PLUGIN_MODULES:
            try:
                mod = importlib.import_module(f"{pkg_name}.{name}")
            except Exception:
                continue
            _register(mod, registry)
        return registry
    pkg = importlib.import_module(pkg_name)
    for _, modname, ispkg in pkgutil.iter_modules(pkg.__path__):
        if ispkg or modname.startswith("_"):
            continue
        try:
            mod = importlib.import_module(f"{pkg_name}.{modname}")
        except Exception:
            continue
        _register(mod, registry)
    return registry


def describe(registry):
    return sorted(registry.keys())
