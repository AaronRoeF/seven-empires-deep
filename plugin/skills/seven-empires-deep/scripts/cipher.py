"""A keyed cipher for the game's few fixed secrets. Standard library only.

It hides spoilers from a casual look at the book or the files. It is not security.
Output: "V1", four hex check characters, then base32 letters and digits (no padding),
so a sealed row survives a table cell.
"""
import base64
import hashlib
import json
import re
from pathlib import Path

VERSION = "V1"
# Frozen: this key opened every older saved game's coded notes, so it keeps the game's first name for good.
_KEY = hashlib.sha256(b"brother hugh begins").digest()


def _keystream(n: int) -> bytes:
    out, i = b"", 0
    while len(out) < n:
        out += hashlib.sha256(_KEY + i.to_bytes(4, "big")).digest()
        i += 1
    return out[:n]


def _check(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:4].upper()


def seal(text: str) -> str:
    data = text.encode("utf-8")
    body = bytes(a ^ b for a, b in zip(data, _keystream(len(data))))
    return VERSION + _check(data) + base64.b32encode(body).decode("ascii").rstrip("=")


def open(sealed: str) -> str:  # noqa: A001 - the name is the interface
    if not sealed.startswith(VERSION) or len(sealed) < 6:
        raise ValueError("not a sealed row, or an unknown cipher version")
    check, b32 = sealed[2:6], sealed[6:]
    try:
        body = base64.b32decode(b32 + "=" * (-len(b32) % 8))
        if base64.b32encode(body).decode("ascii").rstrip("=") != b32:
            raise ValueError("the row is damaged")
        data = bytes(a ^ b for a, b in zip(body, _keystream(len(body))))
        text = data.decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        raise ValueError("the row is damaged") from None
    if _check(data) != check:
        raise ValueError("the check value does not match, the row is damaged")
    return text


def open_label(label: str, path) -> dict:
    """Open the row of the sealed-rows file at path that carries this label."""
    for row in json.loads(Path(path).read_text(encoding="utf-8")):
        if row["label"] == label:
            return {"label": label, "text": open(row["sealed"])}
    raise ValueError(f"no sealed row is labelled {label!r}")


def note_of(label: str, path) -> str:
    """The book's name for a sealed row ("Note 11"): its place in the file, counted from 1."""
    labels = [row["label"] for row in json.loads(Path(path).read_text(encoding="utf-8"))]
    if label not in labels:
        raise ValueError(f"no sealed row is labelled {label!r}")
    return f"Note {labels.index(label) + 1}"


def note_label(label: str, path) -> str:
    """The book lists sealed notes by number ("Note 3"); a number, or "Note 3", names that row of the file.
    Any other label is returned as it is."""
    m = re.fullmatch(r"(?:Note )?(\d+)", str(label).strip())
    if not m:
        return label
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    n = int(m.group(1))
    if not 1 <= n <= len(rows):
        raise ValueError(f"there is no sealed note {n}; there are {len(rows)}")
    return rows[n - 1]["label"]
