"""Modyfikacje szyfrogramu (zadanie 7) oraz analiza wyniku deszyfrowania (zadanie 8)."""
from __future__ import annotations

from tryby import BLOCK, PaddingError, blocks, unpad


def usun_blok(ct: bytes, i: int) -> bytes:
    return ct[:i * BLOCK] + ct[(i + 1) * BLOCK:]


def powiel_blok(ct: bytes, i: int) -> bytes:
    b = ct[i * BLOCK:(i + 1) * BLOCK]
    return ct[:(i + 1) * BLOCK] + b + ct[(i + 1) * BLOCK:]


def zamien_bloki(ct: bytes, i: int, j: int) -> bytes:
    bl = blocks(ct)
    bl[i], bl[j] = bl[j], bl[i]
    return b"".join(bl)


def zmien_bit(ct: bytes, i: int, byte: int, bit: int = 0) -> bytes:
    a = bytearray(ct)
    a[i * BLOCK + byte] ^= 1 << bit
    return bytes(a)


def zmien_bajt(ct: bytes, i: int, byte: int, mask: int = 0xFF) -> bytes:
    a = bytearray(ct)
    a[i * BLOCK + byte] ^= mask
    return bytes(a)


def zamien_bajty(ct: bytes, i: int, b1: int, b2: int) -> bytes:
    a = bytearray(ct)
    p, q = i * BLOCK + b1, i * BLOCK + b2
    a[p], a[q] = a[q], a[p]
    return bytes(a)


def usun_bajt(ct: bytes, i: int, byte: int) -> bytes:
    p = i * BLOCK + byte
    return ct[:p] + ct[p + 1:]


def modyfikacje(ct: bytes, blk: int = 1) -> list[tuple[str, str, bytes]]:
    """Zestaw modyfikacji z zadania 7 (blk = indeks modyfikowanego bloku, od 0)."""
    n = len(blocks(ct))
    blk = min(blk, n - 2) if n >= 2 else 0
    return [
        ("a", f"usunięcie całego bloku C{blk}", usun_blok(ct, blk)),
        ("b", f"powielenie bloku C{blk}", powiel_blok(ct, blk)),
        ("c", f"zamiana bloków C{blk} ↔ C{blk + 1}", zamien_bloki(ct, blk, blk + 1)),
        ("d1", f"zmiana 1 bitu (bajt 5, bit 0) w bloku C{blk}", zmien_bit(ct, blk, 5, 0)),
        ("d2", f"zmiana 1 bajtu (bajt 5 XOR 0xFF) w bloku C{blk}", zmien_bajt(ct, blk, 5)),
        ("e", f"zamiana bajtów 3 ↔ 10 w bloku C{blk}", zamien_bajty(ct, blk, 3, 10)),
        ("f", f"usunięcie 1 bajtu (bajt 5) z bloku C{blk}", usun_bajt(ct, blk, 5)),
    ]


def odszyfruj_bezpiecznie(mode, ct: bytes):
    """Zwraca (surowy_tekst | None, tekst_po_unpad | None, komunikat).
    Gdy długość nie pasuje do trybu blokowego, deszyfrowane są pełne bloki (z adnotacją)."""
    note = []
    data = ct
    if mode.needs_padding and len(ct) % BLOCK:
        note.append(f"BŁĄD: długość {len(ct)} B nie jest wielokrotnością 16 – deszyfrowanie odrzucone; "
                    f"poniżej wynik dla pierwszych {len(ct) // BLOCK} pełnych bloków")
        data = ct[: len(ct) // BLOCK * BLOCK]
    raw = mode.decrypt_raw(data) if data else b""
    if mode.needs_padding:
        try:
            unpad(raw, mode.padding)
            note.append("dopełnienie poprawne")
        except PaddingError as e:
            note.append(f"BŁĄD dopełnienia: {e}")
    return raw, "; ".join(note)


def analiza_blokow(orig: bytes, dec: bytes) -> list[dict]:
    """Klasyfikuje każdy blok odszyfrowanej wiadomości względem oryginału."""
    ob, db = blocks(orig), blocks(dec)
    res = []
    for i, d in enumerate(db):
        o = ob[i] if i < len(ob) else b""
        if d == o:
            res.append({"stan": "OK", "opis": "zgodny"})
            continue
        same = [j for j, x in enumerate(ob) if x == d]
        if same:
            res.append({"stan": "MOVED", "opis": f"= P{same[0]} (blok nienaruszony, inna pozycja)"})
            continue
        n = min(len(o), len(d))
        diff_bytes = sum(1 for k in range(n) if o[k] != d[k]) + abs(len(o) - len(d))
        diff_bits = sum(bin(o[k] ^ d[k]).count("1") for k in range(n))
        res.append({"stan": "BAD", "opis": f"uszkodzony: {diff_bytes}/{max(len(o), len(d))} B, {diff_bits} bit."
                    if o else "nadmiarowy blok", "bytes": diff_bytes})
    return res


def podsumuj(an: list[dict], orig: bytes, dec: bytes) -> str:
    if dec == orig:
        return "identyczna z oryginałem"
    ok = sum(a["stan"] == "OK" for a in an)
    mv = sum(a["stan"] == "MOVED" for a in an)
    bad = [f"P{i}({a['bytes']}B)" for i, a in enumerate(an) if a["stan"] == "BAD" and "bytes" in a]
    extra = sum(a["stan"] == "BAD" and "bytes" not in a for a in an)
    s = f"OK {ok}, przes. {mv}, uszk. {len(bad) + extra}"
    if bad:
        s += ": " + " ".join(bad)
    return s
