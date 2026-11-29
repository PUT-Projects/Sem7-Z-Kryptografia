"""
Biblioteka steganograficzna: ukrywanie informacji w plikach graficznych BMP.

Nośnik i steganogram: wyłącznie format BMP (inne formaty są odrzucane).

Zaimplementowane algorytmy
--------------------------
1. LSB (Least Significant Bit) z modyfikacjami:
   * wybór płaszczyzn bitowych (dowolny podzbiór bitów 0..7, np. tylko LSB, 2 najmłodsze
     bity, albo „nie-najmłodszy” bit 2),
   * wybór kanałów koloru (R, G, B; dla obrazów w odcieniach szarości – kanał L),
   * kierunek zapisu: poziomy (wierszami) lub pionowy (kolumnami),
   * kolejność: sekwencyjna lub pseudolosowa (permutacja pikseli zależna od hasła),
   * opcjonalne szyfrowanie wiadomości AES-256-GCM (klucz z hasła przez PBKDF2-HMAC-SHA256),
   * nagłówek z markerem istnienia, parametrami, długością i sumą kontrolną CRC32,
   * kontrola pojemności (odrzucenie zbyt dużej wiadomości).

2. Patchwork (Bender i in., 1996) – znak wodny wykrywany statystycznie:
   * para pikseli (a_i, b_i) wybierana pseudolosowo na podstawie klucza,
   * osadzanie: a_i += δ, b_i -= δ (dla bitu 0 odwrotnie),
   * detekcja: S = średnia(a_i − b_i); dla obrazu bez znaku E[S] ≈ 0, ze znakiem E[S] ≈ 2δ.
     Decyzja na podstawie statystyki z = S / (σ / √n).

Format nagłówka LSB (32 B = 256 bitów, zawsze w bicie 0 kanałów koloru pierwszych pikseli,
wierszami, bez względu na wybrane parametry – dzięki temu odbiorca odczytuje parametry z obrazu):

    off  rozm  pole
    0    4     MAGIC = b"STEG"            – znacznik istnienia wiadomości
    4    1     wersja formatu (1)
    5    1     maska płaszczyzn bitowych   (bit k = 1 → używany bit k wartości piksela)
    6    1     maska kanałów (1=R, 2=G, 4=B; obraz szary: 1=L)
    7    1     flagi: 1 = kierunek pionowy, 2 = kolejność losowa, 4 = szyfrowanie
    8    4     długość danych (B), big-endian  – zaznaczenie końca wiadomości
    12   16    sól (PBKDF2 i generator permutacji)
    28   4     CRC32 danych

Dane (przed ewentualnym szyfrowaniem): typ(1: 0=tekst, 1=plik) | dł. nazwy(1) | nazwa | treść.
Przy szyfrowaniu: nonce(12) | AES-GCM(dane) (z 16-bajtowym znacznikiem uwierzytelniającym).
"""
from __future__ import annotations

import hashlib
import math
import os
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

MAGIC = b"STEG"
VERSION = 1
HEADER_FMT = ">4sBBBBI16sI"
HEADER_SIZE = struct.calcsize(HEADER_FMT)  # 32
HEADER_BITS = HEADER_SIZE * 8

FLAG_VERTICAL = 1
FLAG_RANDOM = 2
FLAG_ENCRYPTED = 4

TYPE_TEXT, TYPE_FILE = 0, 1
PBKDF2_ITER = 200_000
NONCE_SIZE, TAG_SIZE = 12, 16

SUPPORTED_EXT = ".bmp"          # jedyny obsługiwany format nośnika i steganogramu: BMP
CHANNEL_NAMES = {"R": 1, "G": 2, "B": 4}


class StegoError(Exception):
    """Błąd operacji steganograficznej (komunikat dla użytkownika)."""


class CapacityError(StegoError):
    pass


class NoMessageError(StegoError):
    pass


# --------------------------------------------------------------------------- #
#  Obraz
# --------------------------------------------------------------------------- #
def _bmp_only_error(what: str, path, detail: str) -> StegoError:
    return StegoError(
        f"{what} {path} {detail}. Program obsługuje wyłącznie pliki BMP (*.bmp) – "
        "przekonwertuj obraz do BMP (np. w programie Paint: Zapisz jako → BMP).")


def load_image(path: str | os.PathLike) -> tuple[np.ndarray, str]:
    """Wczytuje obraz BMP jako tablicę uint8 (H, W, C). Zwraca (tablica, tryb).
    Obsługiwane są wyłącznie pliki BMP w trybie RGB (24 bity) lub L (8 bitów, odcienie
    szarości). Inne formaty (PNG, JPEG, GIF, TIFF…) i inne tryby są odrzucane – sprawdzane
    jest rozszerzenie i rzeczywista zawartość pliku."""
    if isinstance(path, (str, os.PathLike)) and Path(path).suffix.lower() != SUPPORTED_EXT:
        if not Path(path).exists():
            raise StegoError(f"Nie znaleziono pliku: {path}")
        raise _bmp_only_error("Plik", path, f"ma rozszerzenie '{Path(path).suffix or '(brak)'}'")
    name = path if isinstance(path, (str, os.PathLike)) else "(dane)"
    try:
        img = Image.open(path)
    except FileNotFoundError:
        raise StegoError(f"Nie znaleziono pliku: {path}")
    except Exception as e:  # noqa: BLE001
        raise StegoError(f"Nie można otworzyć obrazu {path}: {e}")
    with img:                                   # plik zamykany także po odrzuceniu
        if img.format != "BMP":
            raise _bmp_only_error("Plik", name, f"jest w formacie {img.format or 'nieznanym'}, a nie BMP")
        if img.mode not in ("L", "RGB"):
            raise StegoError(
                f"Obraz {name} ma nieobsługiwany tryb {img.mode}. Użyj pliku BMP 24-bitowego (RGB) "
                "lub 8-bitowego w odcieniach szarości.")
        try:
            arr = np.array(img, dtype=np.uint8)
        except Exception as e:  # noqa: BLE001
            raise StegoError(f"Nie można odczytać obrazu {path}: {e}")
        mode = img.mode
    if arr.ndim == 2:
        arr = arr[:, :, None]
    return arr, mode


def save_image(arr: np.ndarray, mode: str, path: str | os.PathLike) -> None:
    """Zapisuje steganogram wyłącznie w formacie BMP (bezstratnym, bez kompresji)."""
    ext = Path(path).suffix.lower()
    if ext != SUPPORTED_EXT:
        raise StegoError(
            f"Nie można zapisać wyniku jako '{ext or '(brak rozszerzenia)'}'. Program zapisuje "
            "steganogramy wyłącznie w formacie BMP – podaj nazwę pliku z rozszerzeniem .bmp.")
    data = arr[:, :, 0] if mode == "L" else arr
    Image.fromarray(data, mode).save(path, format="BMP")


def color_channels(arr: np.ndarray) -> list[int]:
    """Indeksy kanałów koloru: [0] dla obrazu szarego (L), [0, 1, 2] dla RGB."""
    return [0] if arr.shape[2] == 1 else [0, 1, 2]


# --------------------------------------------------------------------------- #
#  Parametry LSB
# --------------------------------------------------------------------------- #
@dataclass
class LsbParams:
    planes: tuple[int, ...] = (0,)        # płaszczyzny bitowe (0 = LSB)
    channels: str = "RGB"                 # podzbiór "RGB"; dla obrazu szarego ignorowany
    vertical: bool = False                # kierunek zapisu: False = poziomo, True = pionowo
    random_order: bool = False            # pseudolosowa kolejność pikseli (wymaga hasła)
    encrypt: bool = False                 # szyfrowanie AES-256-GCM (wymaga hasła)

    def plane_mask(self) -> int:
        if not self.planes:
            raise StegoError("Należy wybrać co najmniej jedną płaszczyznę bitową.")
        m = 0
        for p in self.planes:
            if not 0 <= p <= 7:
                raise StegoError("Numer bitu musi być z zakresu 0..7.")
            m |= 1 << p
        return m

    def channel_mask(self) -> int:
        m = 0
        for c in self.channels.upper():
            if c not in CHANNEL_NAMES:
                raise StegoError(f"Nieznany kanał '{c}' (dozwolone: R, G, B).")
            m |= CHANNEL_NAMES[c]
        if m == 0:
            raise StegoError("Należy wybrać co najmniej jeden kanał.")
        return m

    def describe(self) -> str:
        bits = ", ".join(str(p) for p in sorted(self.planes))
        return (f"bity [{bits}], kanały {self.channels}, "
                f"{'pionowo' if self.vertical else 'poziomo'}, "
                f"{'losowo' if self.random_order else 'sekwencyjnie'}, "
                f"{'szyfrowane AES-GCM' if self.encrypt else 'jawne'}")


def _mask_to_list(mask: int, n: int) -> list[int]:
    return [i for i in range(n) if mask >> i & 1]


def _channels_from_mask(arr: np.ndarray, cmask: int) -> list[int]:
    if arr.shape[2] == 1:                # obraz szary – jedyny kanał L
        return [0]
    return _mask_to_list(cmask, 3)


def _header_pixels(arr: np.ndarray) -> int:
    return math.ceil(HEADER_BITS / len(color_channels(arr)))


# --------------------------------------------------------------------------- #
#  Generator pseudolosowy (permutacja pikseli) i kryptografia
# --------------------------------------------------------------------------- #
def _rng(password: str, salt: bytes, label: bytes) -> np.random.Generator:
    """Generator PCG64 zainicjowany 256-bitowym ziarnem SHA-256(etykieta|sól|hasło)."""
    seed = hashlib.sha256(label + salt + password.encode("utf-8")).digest()
    return np.random.Generator(np.random.PCG64(int.from_bytes(seed, "big")))


def _derive_key(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITER, 32)


def _encrypt(data: bytes, password: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(NONCE_SIZE)
    return nonce + AESGCM(_derive_key(password, salt)).encrypt(nonce, data, MAGIC)


def _decrypt(data: bytes, password: str, salt: bytes) -> bytes:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        return AESGCM(_derive_key(password, salt)).decrypt(data[:NONCE_SIZE], data[NONCE_SIZE:], MAGIC)
    except InvalidTag:
        raise StegoError("Błędne hasło – nie udało się odszyfrować wiadomości (błąd uwierzytelnienia GCM).")


# --------------------------------------------------------------------------- #
#  Bity <-> bajty, rozmieszczenie bitów w obrazie
# --------------------------------------------------------------------------- #
def _to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))      # MSB pierwszy


def _from_bits(bits: np.ndarray) -> bytes:
    return np.packbits(bits.astype(np.uint8)).tobytes()


def _pixel_order(arr: np.ndarray, vertical: bool, random_order: bool,
                 password: str, salt: bytes) -> np.ndarray:
    """Kolejność pikseli (indeksy p = y*W + x) dla danych – bez pikseli nagłówka."""
    h, w = arr.shape[:2]
    idx = np.arange(h * w, dtype=np.int64).reshape(h, w)
    order = idx.T.ravel() if vertical else idx.ravel()
    order = order[order >= _header_pixels(arr)]         # piksele nagłówka są zarezerwowane
    if random_order:
        order = _rng(password, salt, b"LSB-perm").permutation(order)
    return order


def _slots(arr: np.ndarray, pixel_order: np.ndarray, channels: list[int],
           planes: list[int], nbits: int) -> tuple[np.ndarray, np.ndarray]:
    """Pozycje kolejnych bitów: (indeks wartości w spłaszczonej tablicy, numer bitu).
    Kolejność: piksel → kanał → płaszczyzna bitowa."""
    per_px = len(channels) * len(planes)
    npx = math.ceil(nbits / per_px)
    px = pixel_order[:npx]
    C = arr.shape[2]
    vi = (px[:, None, None] * C + np.array(channels)[None, :, None]) + 0 * np.array(planes)[None, None, :]
    pl = np.broadcast_to(np.array(planes)[None, None, :], vi.shape)
    return vi.ravel()[:nbits], pl.ravel()[:nbits]


def _write_bits(flat: np.ndarray, vi: np.ndarray, pl: np.ndarray, bits: np.ndarray) -> None:
    for p in np.unique(pl):
        m = pl == p
        idx = vi[m]
        flat[idx] = (flat[idx] & np.uint8(0xFF ^ (1 << int(p)))) | (bits[m].astype(np.uint8) << np.uint8(p))


def _read_bits(flat: np.ndarray, vi: np.ndarray, pl: np.ndarray) -> np.ndarray:
    return (flat[vi] >> pl.astype(np.uint8)) & 1


def _header_slots(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    order = np.arange(_header_pixels(arr), dtype=np.int64)
    return _slots(arr, order, color_channels(arr), [0], HEADER_BITS)


# --------------------------------------------------------------------------- #
#  Pojemność
# --------------------------------------------------------------------------- #
def payload_overhead(params: LsbParams, filename: str | None = None) -> int:
    name = len(filename.encode("utf-8")) if filename else 0
    return 2 + name + (NONCE_SIZE + TAG_SIZE if params.encrypt else 0)


def capacity_bits(arr: np.ndarray, params: LsbParams) -> int:
    h, w = arr.shape[:2]
    npx = max(h * w - _header_pixels(arr), 0)
    chans = _channels_from_mask(arr, params.channel_mask())
    return npx * len(chans) * len(params.planes)


def capacity_bytes(arr: np.ndarray, params: LsbParams, filename: str | None = None) -> int:
    """Maksymalny rozmiar treści (tekstu/pliku) w bajtach."""
    return max(capacity_bits(arr, params) // 8 - payload_overhead(params, filename), 0)


# --------------------------------------------------------------------------- #
#  LSB – osadzanie i odczyt
# --------------------------------------------------------------------------- #
@dataclass
class Extracted:
    data: bytes
    is_file: bool
    filename: str | None
    params: LsbParams

    @property
    def text(self) -> str:
        return self.data.decode("utf-8", errors="replace")


def lsb_embed(arr: np.ndarray, data: bytes, params: LsbParams, password: str = "",
              filename: str | None = None) -> np.ndarray:
    """Zwraca kopię obrazu z osadzoną wiadomością `data` (tekst w UTF-8 lub zawartość pliku)."""
    if (params.encrypt or params.random_order) and not password:
        raise StegoError("Szyfrowanie i kolejność losowa wymagają podania hasła.")
    if arr.shape[0] * arr.shape[1] <= _header_pixels(arr):
        raise CapacityError("Obraz jest zbyt mały, aby pomieścić nawet nagłówek.")
    pmask, cmask = params.plane_mask(), params.channel_mask()
    if arr.shape[2] == 1:
        cmask = 1
    name_b = filename.encode("utf-8")[:255] if filename else b""
    payload = bytes([TYPE_FILE if filename else TYPE_TEXT, len(name_b)]) + name_b + data

    cap = capacity_bytes(arr, params, filename)
    if len(data) > cap:
        raise CapacityError(
            f"Wiadomość jest za duża: {len(data)} B, a pojemność obrazu przy wybranych "
            f"parametrach wynosi {cap} B. Wybierz większy obraz, więcej bitów lub kanałów.")

    salt = os.urandom(16)
    if params.encrypt:
        payload = _encrypt(payload, password, salt)
    flags = (FLAG_VERTICAL * params.vertical) | (FLAG_RANDOM * params.random_order) \
        | (FLAG_ENCRYPTED * params.encrypt)
    header = struct.pack(HEADER_FMT, MAGIC, VERSION, pmask, cmask, flags,
                         len(payload), salt, zlib.crc32(payload))

    out = arr.copy()
    flat = out.reshape(-1)
    vi, pl = _header_slots(out)
    _write_bits(flat, vi, pl, _to_bits(header))

    bits = _to_bits(payload)
    order = _pixel_order(out, params.vertical, params.random_order, password, salt)
    vi, pl = _slots(out, order, _channels_from_mask(out, cmask),
                    _mask_to_list(pmask, 8), len(bits))
    _write_bits(flat, vi, pl, bits)
    return out


def read_header(arr: np.ndarray) -> tuple[LsbParams, int, bytes, int] | None:
    """Odczytuje nagłówek; zwraca None, gdy obraz nie zawiera wiadomości."""
    if arr.shape[0] * arr.shape[1] <= _header_pixels(arr):
        return None
    vi, pl = _header_slots(arr)
    hb = _from_bits(_read_bits(arr.reshape(-1), vi, pl))
    magic, ver, pmask, cmask, flags, length, salt, crc = struct.unpack(HEADER_FMT, hb)
    if magic != MAGIC or ver != VERSION or pmask == 0 or cmask == 0:
        return None
    chans = "".join(n for n, b in CHANNEL_NAMES.items() if cmask & b) or "R"
    params = LsbParams(planes=tuple(_mask_to_list(pmask, 8)), channels=chans,
                       vertical=bool(flags & FLAG_VERTICAL),
                       random_order=bool(flags & FLAG_RANDOM),
                       encrypt=bool(flags & FLAG_ENCRYPTED))
    return params, length, salt, crc


def lsb_extract(arr: np.ndarray, password: str = "") -> Extracted:
    hdr = read_header(arr)
    if hdr is None:
        raise NoMessageError("Obraz nie zawiera wiadomości ukrytej tym programem (brak znacznika STEG).")
    params, length, salt, crc = hdr
    if (params.encrypt or params.random_order) and not password:
        raise StegoError("Wiadomość jest chroniona hasłem (szyfrowanie lub kolejność losowa) – podaj hasło.")
    if length * 8 > capacity_bits(arr, params):
        raise StegoError("Uszkodzony nagłówek: zapisana długość przekracza pojemność obrazu.")
    order = _pixel_order(arr, params.vertical, params.random_order, password, salt)
    vi, pl = _slots(arr, order, _channels_from_mask(arr, params.channel_mask()),
                    list(params.planes), length * 8)
    payload = _from_bits(_read_bits(arr.reshape(-1), vi, pl))
    if zlib.crc32(payload) != crc:
        if params.random_order:
            raise StegoError("Błąd sumy kontrolnej CRC32 – błędne hasło lub obraz został zmodyfikowany.")
        raise StegoError("Błąd sumy kontrolnej CRC32 – obraz został zmodyfikowany (np. kompresja stratna).")
    if params.encrypt:
        payload = _decrypt(payload, password, salt)
    typ, nlen = payload[0], payload[1]
    name = payload[2:2 + nlen].decode("utf-8", errors="replace") if typ == TYPE_FILE else None
    return Extracted(payload[2 + nlen:], typ == TYPE_FILE, name, params)


# --------------------------------------------------------------------------- #
#  Patchwork
# --------------------------------------------------------------------------- #
@dataclass
class PatchworkResult:
    z: float                 # statystyka testu obecności znaku
    present: bool            # decyzja (z > próg)
    mean_diff: float         # S = średnia(a − b) w grupie obecności
    bits: np.ndarray         # odczytane bity identyfikatora
    data: bytes              # odczytany identyfikator
    pairs_per_group: int


def _patchwork_pairs(h: int, w: int, key: str, groups: int, pairs_per_group: int | None):
    npx = h * w
    k = pairs_per_group or min(5000, npx // (2 * groups))
    if k < 10 or 2 * k * groups > npx:
        raise CapacityError("Obraz jest zbyt mały dla zadanej liczby par patchwork.")
    perm = _rng(key, b"", b"patchwork").permutation(npx)[: 2 * k * groups]
    a = perm[0::2].reshape(groups, k)
    b = perm[1::2].reshape(groups, k)
    return a, b, k


def patchwork_embed(arr: np.ndarray, key: str, delta: int = 3, watermark: bytes = b"",
                    pairs_per_group: int | None = None) -> np.ndarray:
    """Osadza znak wodny: grupa 0 = obecność znaku, grupy 1..8n = bity identyfikatora."""
    if not key:
        raise StegoError("Patchwork wymaga klucza (hasła).")
    h, w, C = arr.shape
    bits = np.concatenate([[1], _to_bits(watermark)]) if watermark else np.array([1])
    a, b, _ = _patchwork_pairs(h, w, key, len(bits), pairs_per_group)
    sign = np.where(bits == 1, 1, -1)[:, None] * delta            # (grupy, 1)
    out = arr.astype(np.int16).reshape(h * w, C)
    chans = color_channels(arr)
    for c in chans:
        out[a, c] += sign
        out[b, c] -= sign
    return np.clip(out, 0, 255).astype(np.uint8).reshape(h, w, C)


def patchwork_detect(arr: np.ndarray, key: str, watermark_len: int = 0,
                     pairs_per_group: int | None = None, threshold: float = 4.0) -> PatchworkResult:
    h, w, C = arr.shape
    groups = 1 + 8 * watermark_len
    a, b, k = _patchwork_pairs(h, w, key, groups, pairs_per_group)
    lum = arr.reshape(h * w, C)[:, color_channels(arr)].astype(np.float64).mean(axis=1)
    d = lum[a] - lum[b]                                          # (grupy, k)
    s = d.mean(axis=1)
    sd = d[0].std(ddof=1) or 1e-9
    z = float(s[0] / (sd / math.sqrt(k)))
    bits = (s[1:] > 0).astype(np.uint8)
    data = _from_bits(bits) if watermark_len else b""
    return PatchworkResult(z, z > threshold, float(s[0]), bits, data, k)


# --------------------------------------------------------------------------- #
#  Miary jakości
# --------------------------------------------------------------------------- #
def mse(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))


def psnr(a: np.ndarray, b: np.ndarray) -> float:
    m = mse(a, b)
    return float("inf") if m == 0 else 10 * math.log10(255 ** 2 / m)
