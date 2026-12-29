import threading, time, queue
from collections import deque

NAME = "chat"

try:
    from PyQt5 import QtCore, QtGui, QtWidgets
    _IMPORT_ERR = None
except Exception as _e:
    QtCore = QtGui = QtWidgets = None
    _IMPORT_ERR = _e

_LOCK = threading.Lock()
_UI_Q = queue.Queue()
_IN_Q = deque()
_STATE = {"thread": None, "app": None, "win": None, "open": False, "err": None,
          "opened": threading.Event(), "ready": threading.Event()}


def _mk_window():
    class ChatWindow(QtWidgets.QWidget):
        def __init__(self):
            super().__init__()
            self.force_close = False
            self.entries = []
            self.setWindowTitle("Support Chat")
            self.setWindowFlags(QtCore.Qt.Window | QtCore.Qt.CustomizeWindowHint |
                                QtCore.Qt.WindowTitleHint | QtCore.Qt.WindowStaysOnTopHint)
            self.resize(430, 500)
            self.setStyleSheet(
                "QWidget { background: #ffffff; color: #111111; font-family: 'Segoe UI'; font-size: 10pt; }"
                "QLabel#title { font-size: 13pt; font-weight: 600; color: #111111; padding: 2px; }"
                "QLabel#hint { color: #7a7a7a; font-size: 9pt; padding: 0px 2px 2px 2px; }"
                "QTextBrowser { background: #ffffff; color: #111111; border: 1px solid #d9d9d9;"
                " border-radius: 8px; padding: 8px; }"
                "QLineEdit { background: #ffffff; color: #111111; border: 1px solid #cfcfcf;"
                " border-radius: 8px; padding: 8px; selection-background-color: #cfe3ff;"
                " selection-color: #111111; }"
                "QLineEdit:focus { border: 1px solid #7aa7ff; }"
                "QPushButton { background: #ffffff; color: #111111; border: 1px solid #cfcfcf;"
                " border-radius: 8px; padding: 8px 16px; font-weight: 600; }"
                "QPushButton:hover { background: #f3f6ff; border-color: #7aa7ff; }"
                "QPushButton:pressed { background: #e8f0ff; }"
                "QScrollBar:vertical { background: #ffffff; width: 10px; margin: 2px; }"
                "QScrollBar::handle:vertical { background: #d4d4d4; border-radius: 4px; min-height: 24px; }"
                "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
            )
            lay = QtWidgets.QVBoxLayout(self)
            lay.setContentsMargins(14, 12, 14, 14)
            lay.setSpacing(8)
            title = QtWidgets.QLabel("Support Chat")
            title.setObjectName("title")
            lay.addWidget(title)
            hint = QtWidgets.QLabel("Live chat with support")
            hint.setObjectName("hint")
            lay.addWidget(hint)
            self.log = QtWidgets.QTextBrowser()
            self.log.setOpenExternalLinks(False)
            self.log.setReadOnly(True)
            lay.addWidget(self.log, 1)
            row = QtWidgets.QHBoxLayout()
            row.setSpacing(8)
            self.input = QtWidgets.QLineEdit()
            self.input.setPlaceholderText("Type your message...")
            self.btn = QtWidgets.QPushButton("Send")
            row.addWidget(self.input, 1)
            row.addWidget(self.btn)
            lay.addLayout(row)
            self.btn.clicked.connect(self._send)
            self.input.returnPressed.connect(self._send)
            self.append("sys", "Support is connected. Type your message below.")
            self.show()
            self.raise_()
            self.activateWindow()

        @staticmethod
        def _esc(text):
            return (str(text).replace("&", "&amp;").replace("<", "&lt;")
                    .replace(">", "&gt;").replace("\n", "<br>"))

        def append(self, who, text):
            self.entries.append((who, text))
            body = self._esc(text)
            if who == "you":
                html = (f'<div style="margin:7px 0; text-align:right; color:#111111;">{body} '
                        f'<span style="color:#8a8a8a; font-weight:600;">You</span></div>')
            elif who == "agent":
                html = (f'<div style="margin:7px 0; color:#111111;"><span style="color:#5b78b8; '
                        f'font-weight:600;">Support</span>&nbsp; {body}</div>')
            else:
                html = f'<div style="margin:7px 0; color:#777777;">{body}</div>'
            self.log.append(html)
            sb = self.log.verticalScrollBar()
            sb.setValue(sb.maximum())

        def _send(self):
            text = self.input.text().strip()
            if not text:
                return
            self.input.clear()
            self.append("you", text)
            with _LOCK:
                _IN_Q.append(text)

        def closeEvent(self, event):
            if self.force_close:
                event.accept()
            else:
                event.ignore()

        def keyPressEvent(self, event):
            if event.key() == QtCore.Qt.Key_Escape:
                event.ignore()
                return
            super().keyPressEvent(event)

    return ChatWindow()


def _drain_ui():
    while True:
        try:
            kind, payload = _UI_Q.get_nowait()
        except queue.Empty:
            break
        win = _STATE.get("win")
        if kind == "open":
            if win is None:
                win = _mk_window()
                _STATE["win"] = win
            else:
                win.show()
                win.raise_()
                win.activateWindow()
            _STATE["open"] = True
            _STATE["opened"].set()
        elif kind == "server" and win is not None:
            win.append("agent", payload)
        elif kind == "close":
            _STATE["win"] = None
            _STATE["open"] = False
            if win is not None:
                win.force_close = True
                win.close()
                win.deleteLater()
            _STATE["opened"].set()


def _ui_main():
    try:
        if QtWidgets is None:
            raise RuntimeError(f"PyQt5 unavailable: {_IMPORT_ERR}")
        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(["SupportChat"])
        app.setQuitOnLastWindowClosed(False)
        _STATE["app"] = app
        timer = QtCore.QTimer()
        timer.timeout.connect(_drain_ui)
        timer.start(60)
        _STATE["ready"].set()
        app.exec_()
    except Exception as e:
        _STATE["err"] = str(e)
        _STATE["ready"].set()
        _STATE["opened"].set()


def open_chat(args=None):
    with _LOCK:
        if _STATE["win"] is not None and _STATE["open"]:
            _UI_Q.put(("open", None))
            return {"ok": True, "output": "chat already open"}
        _STATE["err"] = None
        _STATE["opened"].clear()
        t = _STATE.get("thread")
        if t is None or not t.is_alive():
            _STATE["ready"].clear()
            t = threading.Thread(target=_ui_main, name="chat-ui", daemon=True)
            _STATE["thread"] = t
            t.start()
    if not _STATE["ready"].wait(10):
        return {"ok": False, "error": "chat ui failed to start"}
    if _STATE["err"]:
        return {"ok": False, "error": _STATE["err"]}
    _UI_Q.put(("open", None))
    if not _STATE["opened"].wait(10):
        return {"ok": False, "error": "chat window failed to open"}
    if _STATE["err"]:
        return {"ok": False, "error": _STATE["err"]}
    return {"ok": True, "output": "chat opened"}


def send_chat(args=None):
    text = " ".join(args).strip() if args else ""
    if not text:
        return {"ok": False, "error": "empty message"}
    with _LOCK:
        is_open = _STATE["win"] is not None and _STATE["open"]
    if not is_open:
        return {"ok": False, "error": "chat is not open"}
    _UI_Q.put(("server", text))
    return {"ok": True, "output": "sent"}


def recv_chat(args=None):
    with _LOCK:
        if not _IN_Q:
            return {"ok": True, "output": ""}
        items = list(_IN_Q)
        _IN_Q.clear()
    return {"ok": True, "output": "\n".join(items), "count": len(items)}


def close_chat(args=None):
    with _LOCK:
        if _STATE["win"] is None:
            return {"ok": True, "output": "chat already closed"}
    _UI_Q.put(("close", None))
    deadline = time.time() + 4
    while time.time() < deadline:
        with _LOCK:
            if _STATE["win"] is None:
                return {"ok": True, "output": "chat closed"}
        time.sleep(0.03)
    return {"ok": True, "output": "chat close requested"}


COMMANDS = {"chat_open": open_chat, "chat_send": send_chat,
            "chat_recv": recv_chat, "chat_close": close_chat}
