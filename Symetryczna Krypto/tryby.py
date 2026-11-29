"""
Własna implementacja trybów pracy szyfru blokowego AES na bazie gotowego ECB.

Algorytm AES-ECB z biblioteki `cryptography` jest traktowany jako CZARNA SKRZYNKA
(funkcja E_K(blok) / D_K(blok)). Pozostałe tryby (CBC i CTR)
oraz metody dopełniania są zaimplementowane samodzielnie w tym pliku.

Alfabet wejściowy:  dowolne bajty 0x00–0xFF (tekst jest kodowany w UTF-8).
Alfabet wyjściowy:  dowolne bajty 0x00–0xFF (prezentowane jako HEX / bity / Base64).
"""
from __future__ import annotations

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

BLOCK = 16  # rozmiar bloku AES w bajtach (128 bitów)


# --------------------------------------------------------------------------- #
#  Czarna skrzynka: AES w trybie ECB (jedyny element wzięty z biblioteki)
# --------------------------------------------------------------------------- #
class AesEcbBlackBox:
    """Opakowanie gotowego AES-ECB. Przyjmuje dane o długości k*16 bajtów."""

    def __init__(self, key: bytes):
        if len(key) not in (16, 24, 32):
            raise ValueError("Klucz AES musi mieć 16, 24 lub 32 bajty (128/192/256 bitów).")
        self._cipher = Cipher(algorithms.AES(key), modes.ECB())

    def encrypt(self, data: bytes) -> bytes:
        if len(data) % BLOCK:
            raise ValueError("ECB: długość danych musi być wielokrotnością 16 B.")
        enc = self._cipher.encryptor()
        return enc.update(data) + enc.finalize()

    def decrypt(self, data: bytes) -> bytes:
        if len(data) % BLOCK:
            raise ValueError("ECB: długość szyfrogramu musi być wielokrotnością 16 B.")
        dec = self._cipher.decryptor()
        return dec.update(data) + dec.finalize()


# --------------------------------------------------------------------------- #
#  Dopełnianie (padding)
# --------------------------------------------------------------------------- #
class PaddingError(ValueError):
    pass


def pad(data: bytes, method: str = "PKCS7", bs: int = BLOCK) -> bytes:
    n = bs - (len(data) % bs)  # zawsze 1..bs  (pełny blok, gdy dane są wyrównane)
    if method == "PKCS7":
        return data + bytes([n]) * n
    if method == "ANSIX923":
        return data + b"\x00" * (n - 1) + bytes([n])
    if method == "ISO7816":
        return data + b"\x80" + b"\x00" * (n - 1)
    if method == "ZERO":  # niejednoznaczne, gdy dane kończą się bajtami 0x00
        return data if len(data) % bs == 0 else data + b"\x00" * n
    if method == "NONE":
        if len(data) % bs:
            raise PaddingError("Bez dopełnienia długość musi być wielokrotnością bloku.")
        return data
    raise ValueError(f"Nieznana metoda dopełnienia: {method}")


def unpad(data: bytes, method: str = "PKCS7", bs: int = BLOCK) -> bytes:
    if method == "NONE":
        return data
    if not data or len(data) % bs:
        raise PaddingError("Długość danych nie jest wielokrotnością bloku.")
    if method == "PKCS7":
        n = data[-1]
        if not 1 <= n <= bs or data[-n:] != bytes([n]) * n:
            raise PaddingError("Niepoprawne dopełnienie PKCS#7.")
        return data[:-n]
    if method == "ANSIX923":
        n = data[-1]
        if not 1 <= n <= bs or data[-n:-1] != b"\x00" * (n - 1):
            raise PaddingError("Niepoprawne dopełnienie ANSI X.923.")
        return data[:-n]
    if method == "ISO7816":
        stripped = data.rstrip(b"\x00")
        if not stripped or stripped[-1] != 0x80 or len(data) - len(stripped) >= bs:
            raise PaddingError("Niepoprawne dopełnienie ISO/IEC 7816-4.")
        return stripped[:-1]
    if method == "ZERO":
        return data.rstrip(b"\x00")
    raise ValueError(f"Nieznana metoda dopełnienia: {method}")


PADDINGS = ["PKCS7", "ANSIX923", "ISO7816", "ZERO", "NONE"]


# --------------------------------------------------------------------------- #
#  Pomocnicze
# --------------------------------------------------------------------------- #
def xor(a: bytes, b: bytes) -> bytes:
    return (int.from_bytes(a, "big") ^ int.from_bytes(b[: len(a)], "big")).to_bytes(len(a), "big")


def blocks(data: bytes, bs: int = BLOCK) -> list[bytes]:
    return [data[i:i + bs] for i in range(0, len(data), bs)]


# --------------------------------------------------------------------------- #
#  Tryby pracy
# --------------------------------------------------------------------------- #
class Mode:
    name = "?"
    needs_padding = True   # tryby blokowe wymagają dopełnienia
    needs_iv = True

    def __init__(self, key: bytes, iv: bytes | None = None, padding: str = "PKCS7"):
        self.E = AesEcbBlackBox(key)
        if self.needs_iv:
            if iv is None or len(iv) != BLOCK:
                raise ValueError(f"{self.name}: wymagany wektor IV/nonce o długości 16 B.")
        self.iv = iv
        self.padding = padding if self.needs_padding else "NONE"

    # surowe operacje (bez dopełnienia) -- przydatne do badań
    def encrypt_raw(self, data: bytes) -> bytes: ...
    def decrypt_raw(self, data: bytes) -> bytes: ...

    def encrypt(self, plaintext: bytes) -> bytes:
        return self.encrypt_raw(pad(plaintext, self.padding) if self.needs_padding else plaintext)

    def decrypt(self, ciphertext: bytes) -> bytes:
        raw = self.decrypt_raw(ciphertext)
        return unpad(raw, self.padding) if self.needs_padding else raw


class ECB(Mode):
    """C_i = E(P_i).  Każdy blok niezależnie."""
    name = "ECB"
    needs_iv = False

    def encrypt_raw(self, data):
        return self.E.encrypt(data)

    def decrypt_raw(self, data):
        return self.E.decrypt(data)


class CBC(Mode):
    """C_i = E(P_i XOR C_{i-1}),  C_0 = IV;   P_i = D(C_i) XOR C_{i-1}."""
    name = "CBC"

    def encrypt_raw(self, data):
        prev, out = self.iv, []
        for p in blocks(data):
            prev = self.E.encrypt(xor(p, prev))
            out.append(prev)
        return b"".join(out)

    def decrypt_raw(self, data):
        if len(data) % BLOCK:
            raise PaddingError("CBC: długość szyfrogramu nie jest wielokrotnością 16 B.")
        d = self.E.decrypt(data)  # deszyfrowanie CBC da się zrównoleglić
        prev = self.iv + data[:-BLOCK]
        return xor(d, prev)


class CTR(Mode):
    """C_i = P_i XOR E(nonce + i).  Licznik 128-bitowy, start od wartości IV."""
    name = "CTR"
    needs_padding = False

    def _keystream(self, n):
        nb = (n + BLOCK - 1) // BLOCK
        start = int.from_bytes(self.iv, "big")
        ctrs = b"".join(((start + i) % (1 << 128)).to_bytes(BLOCK, "big") for i in range(nb))
        return self.E.encrypt(ctrs)[:n]  # wszystkie bloki licznika naraz (równolegle)

    def encrypt_raw(self, data):
        return xor(data, self._keystream(len(data))) if data else b""

    decrypt_raw = encrypt_raw


MODES: dict[str, type[Mode]] = {"ECB": ECB, "CBC": CBC, "CTR": CTR}
