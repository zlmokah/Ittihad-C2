import base64, hashlib, hmac, json, os, struct, zlib
import config

_MAGIC = b"IT"
_HDR = struct.Struct(">2s8sI")
_TAGLEN = 32
_MAX = 64 * 1024 * 1024


def _keys():
    root = hashlib.sha256(str(getattr(config, "PSK", config.REQ_TOKEN)).encode()).digest()
    enc = hmac.new(root, b"ittihad-enc", hashlib.sha256).digest()
    mac = hmac.new(root, b"ittihad-mac", hashlib.sha256).digest()
    return enc, mac


def _keystream_xor(key, nonce, data):
    n = len(data)
    if not n:
        return b""
    blocks = b"".join(
        hashlib.sha256(key + nonce + struct.pack(">I", ctr)).digest()
        for ctr in range((n + 31) // 32)
    )
    mixed = int.from_bytes(data, "big") ^ int.from_bytes(blocks[:n], "big")
    return mixed.to_bytes(n, "big")


def pack(obj):
    raw = json.dumps(obj, separators=(",", ":")).encode("utf-8", "surrogatepass")
    flag = 0
    if len(raw) > 512:
        comp = zlib.compress(raw, 6)
        if len(comp) < len(raw):
            raw, flag = comp, 1
    body = bytes([flag]) + raw
    enc_key, mac_key = _keys()
    nonce = os.urandom(8)
    ct = _keystream_xor(enc_key, nonce, body)
    hdr = _HDR.pack(_MAGIC, nonce, len(ct))
    tag = hmac.new(mac_key, hdr + ct, hashlib.sha256).digest()
    return hdr + ct + tag


def _read_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf.extend(chunk)
    return bytes(buf)


def unpack(sock):
    head = _read_exact(sock, _HDR.size)
    if not head:
        return None
    magic, nonce, size = _HDR.unpack(head)
    if magic != _MAGIC:
        raise ValueError("bad magic")
    if size > _MAX:
        raise ValueError("frame too big")
    rest = _read_exact(sock, size + _TAGLEN)
    if rest is None:
        return None
    ct, tag = rest[:size], rest[size:]
    enc_key, mac_key = _keys()
    want = hmac.new(mac_key, head + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, want):
        raise ValueError("bad frame auth")
    body = _keystream_xor(enc_key, nonce, ct)
    if not body:
        return None
    flag, raw = body[0], body[1:]
    if flag == 1:
        raw = zlib.decompress(raw)
    return json.loads(raw.decode("utf-8", "surrogatepass"))


def b64(data):
    return base64.b64encode(data).decode()


def unb64(text):
    return base64.b64decode(text.encode())


def send(sock, obj):
    sock.sendall(pack(obj))


def recv(sock):
    return unpack(sock)
