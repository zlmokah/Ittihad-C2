"""Pure-python AES-GCM (128/256-bit keys, 96-bit nonce) fallback."""


def _mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = ((a << 1) ^ 0x11B) if a & 0x80 else (a << 1)
        b >>= 1
    return r & 0xFF


def _inv(a):
    if a == 0:
        return 0
    r = 1
    for _ in range(254):
        r = _mul(r, a)
    return r


def _rotl8(x, s):
    return ((x << s) | (x >> (8 - s))) & 0xFF


def _mk_sbox():
    box = [0] * 256
    for i in range(256):
        b = _inv(i)
        box[i] = b ^ _rotl8(b, 1) ^ _rotl8(b, 2) ^ _rotl8(b, 3) ^ _rotl8(b, 4) ^ 0x63
    return box


_SBOX = _mk_sbox()


class AES:
    def __init__(self, key):
        nk = len(key) // 4
        if nk not in (4, 6, 8):
            raise ValueError("bad key size")
        self.nk = nk
        self.nr = {4: 10, 6: 12, 8: 14}[nk]
        w = [list(key[i:i + 4]) for i in range(0, len(key), 4)]
        rcon = 1
        for i in range(nk, 4 * (self.nr + 1)):
            t = w[i - 1][:]
            if i % nk == 0:
                t = t[1:] + t[:1]
                t = [_SBOX[x] for x in t]
                t[0] ^= rcon
                rcon = _mul(rcon, 2)
            elif nk > 6 and i % nk == 4:
                t = [_SBOX[x] for x in t]
            w.append([w[i - nk][j] ^ t[j] for j in range(4)])
        self.rk = []
        for r in range(self.nr + 1):
            row = []
            for word in w[4 * r:4 * r + 4]:
                row.extend(word)
            self.rk.append(row)

    @staticmethod
    def _shift(s):
        out = s[:]
        for r in range(1, 4):
            row = [s[r + 4 * c] for c in range(4)]
            row = row[r:] + row[:r]
            for c in range(4):
                out[r + 4 * c] = row[c]
        return out

    @staticmethod
    def _mix(s):
        out = [0] * 16
        for c in range(4):
            a = s[4 * c:4 * c + 4]
            out[4 * c] = _mul(a[0], 2) ^ _mul(a[1], 3) ^ a[2] ^ a[3]
            out[4 * c + 1] = a[0] ^ _mul(a[1], 2) ^ _mul(a[2], 3) ^ a[3]
            out[4 * c + 2] = a[0] ^ a[1] ^ _mul(a[2], 2) ^ _mul(a[3], 3)
            out[4 * c + 3] = _mul(a[0], 3) ^ a[1] ^ a[2] ^ _mul(a[3], 2)
        return out

    def encrypt_block(self, block):
        s = list(block)
        rk = self.rk
        s = [a ^ b for a, b in zip(s, rk[0])]
        for r in range(1, self.nr):
            s = [_SBOX[x] for x in s]
            s = self._shift(s)
            s = self._mix(s)
            s = [a ^ b for a, b in zip(s, rk[r])]
        s = [_SBOX[x] for x in s]
        s = self._shift(s)
        s = [a ^ b for a, b in zip(s, rk[self.nr])]
        return bytes(s)


def _ghash(h, data):
    y = 0
    for i in range(0, len(data), 16):
        block = data[i:i + 16].ljust(16, b"\x00")
        y ^= int.from_bytes(block, "big")
        z = 0
        v = h
        for bit in range(127, -1, -1):
            if (y >> bit) & 1:
                z ^= v
            v = (v >> 1) ^ 0xE1000000000000000000000000000000 if v & 1 else v >> 1
        y = z
    return y


def _gctr(aes, j0, data):
    out = bytearray()
    prefix = j0[:12]
    ctr = int.from_bytes(j0[12:], "big")
    for i in range(0, len(data), 16):
        ctr = (ctr + 1) & 0xFFFFFFFF
        ks = aes.encrypt_block(prefix + ctr.to_bytes(4, "big"))
        block = data[i:i + 16]
        out.extend(bytes(a ^ b for a, b in zip(block, ks)))
    return bytes(out)


def _tag(aes, h, nonce, ct):
    j0 = nonce + b"\x00\x00\x00\x01"
    pad = (-len(ct)) % 16
    lens = (0).to_bytes(8, "big") + (len(ct) * 8).to_bytes(8, "big")
    s = _ghash(h, ct + b"\x00" * pad + lens)
    e = aes.encrypt_block(j0)
    return bytes(a ^ b for a, b in zip(e, s.to_bytes(16, "big")))


def decrypt(nonce, ct, tag, key):
    if len(nonce) != 12:
        raise ValueError("nonce must be 12 bytes")
    aes = AES(key)
    h = int.from_bytes(aes.encrypt_block(b"\x00" * 16), "big")
    if not _tag(aes, h, nonce, ct) == tag:
        raise ValueError("gcm tag mismatch")
    return _gctr(aes, nonce + b"\x00\x00\x00\x01", ct)


def encrypt(nonce, pt, key):
    if len(nonce) != 12:
        raise ValueError("nonce must be 12 bytes")
    aes = AES(key)
    h = int.from_bytes(aes.encrypt_block(b"\x00" * 16), "big")
    ct = _gctr(aes, nonce + b"\x00\x00\x00\x01", pt)
    return ct, _tag(aes, h, nonce, ct)
