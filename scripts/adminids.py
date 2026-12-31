"""The Telegram ids of the administrators: scripts/admins.txt keeps them encrypted, like every other id in this public repository.

A line of the file is «enc:…» (the key comes from the bot token) or a plain number. The bot replaces a plain number with «enc:…» by itself
within minutes (seal, called from bot.wait) and save.sh commits it. After a change of the bot token write the number again."""
import base64
import hashlib
import os
from pathlib import Path

FILE = Path(__file__).resolve().parent / "admins.txt"


def _key(token):
    return hashlib.sha256(("subs:" + token).encode()).digest()


def enc(token, n):
    nonce = os.urandom(8)
    ks = hashlib.sha256(_key(token) + nonce).digest()
    raw = str(n).encode().ljust(24, b" ")
    return base64.b64encode(nonce + bytes(a ^ b for a, b in zip(raw, ks[:24]))).decode()


def dec(token, t):
    """→ the id, None — not readable with this token."""
    try:
        b = base64.b64decode(t)
        ks = hashlib.sha256(_key(token) + b[:8]).digest()
        return int(bytes(a ^ b_ for a, b_ in zip(b[8:], ks[:24])).decode().strip())
    except Exception:  # noqa: BLE001
        return None


def ids(token, file=None):
    try:
        lines = Path(file or FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    out = set()
    for x in (ln.split("#")[0].strip() for ln in lines):
        n = dec(token, x[4:]) if x.startswith("enc:") else int(x) if x.isdigit() else None
        if n:
            out.add(n)
    return out


def seal(token, file=None):
    """Plain numbers → «enc:…». → True when the file was changed."""
    f = Path(file or FILE)
    if not token:
        return False
    old = f.read_text(encoding="utf-8")
    new = "".join(f"enc:{enc(token, x.split('#')[0].strip())}\n" if x.split("#")[0].strip().isdigit() else x + "\n" for x in old.splitlines())
    if new == old:
        return False
    f.write_text(new, encoding="utf-8")
    return True
