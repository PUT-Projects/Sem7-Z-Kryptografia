"""
kw.py – rdzeń kryptografii wizualnej (schemat Naora–Shamira).

Konwencja: obraz binarny to tablica numpy typu bool, w której
    True  (1) = piksel CZARNY,
    False (0) = piksel BIAŁY
(tak jak w macierzach M0/M1 z materiałów: „1 oznacza kolor czarny, 0 – biały”).

Nałożenie udziałów (folii) to suma logiczna OR: subpiksel jest czarny,
jeśli jest czarny na którejkolwiek folii.

Zaimplementowane schematy:
  * "1x2"  – wersja najprostsza (zadanie 1): piksel → 2 subpiksele obok siebie,
             2 udziały, BEZ korekcji zniekształcenia formatu (obraz 2× szerszy),
             z pozostawionym zaszumieniem (biały → szary 50%).
  * "2x2"  – rozszerzenie: piksel → blok 2×2, 6 wzorów (po 2 czarne subpiksele),
             proporcje obrazu zachowane (korekcja zniekształcenia).
  * "nxn"  – rozszerzenie: schemat (n, n) dla n ≥ 2 udziałów; m = 2^(n-1) subpikseli,
             macierze bazowe: kolumny parzystej wagi (biały) / nieparzystej wagi (czarny).
Dodatkowo: redukcja zaszumienia po złożeniu, binaryzacja obrazów kolorowych
(próg stały, metoda Otsu, dithering Floyda–Steinberga).
"""
from __future__ import annotations

import itertools
import secrets
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

# ---------------------------------------------------------------- ograniczenia
MAX_INPUT_PIXELS = 4_000_000      # maks. liczba pikseli obrazu sekretu (np. 2000×2000)
MAX_OUTPUT_PIXELS = 64_000_000    # maks. liczba subpikseli jednego udziału
MAX_SHARES = 8                    # schemat (n,n): 2 ≤ n ≤ 8 (m = 2^(n-1) ≤ 128)
SCHEMES = ("1x2", "2x2", "nxn")


class KWError(ValueError):
    """Błąd danych wejściowych kryptografii wizualnej (komunikat dla użytkownika)."""


def _rng(seed: int | None) -> np.random.Generator:
    # Brak ziarna → ziarno z systemowego CSPRNG (moduł secrets), aby udziały były
    # nieprzewidywalne. Ziarno podaje się tylko w testach (powtarzalność wyników).
    return np.random.default_rng(secrets.randbits(128) if seed is None else seed)


# ---------------------------------------------------------------- opis schematu
@dataclass(frozen=True)
class Scheme:
    name: str            # "1x2", "2x2" lub "nxn"
    n: int               # liczba udziałów
    bh: int              # wysokość bloku subpikseli
    bw: int              # szerokość bloku subpikseli

    @property
    def m(self) -> int:  # liczba subpikseli na piksel
        return self.bh * self.bw

    def describe(self) -> str:
        return (f"schemat {self.name}: n={self.n} udziały, piksel → blok {self.bh}×{self.bw} "
                f"({self.m} subpiksele)")


def block_shape(m: int) -> tuple[int, int]:
    """Możliwie kwadratowy układ m subpikseli: 2→1×2, 4→2×2, 8→2×4, 16→4×4 …"""
    bh = 1 << ((m.bit_length() - 1) // 2)
    return bh, m // bh


def make_scheme(name: str = "1x2", n: int = 2) -> Scheme:
    if name == "1x2":
        return Scheme("1x2", 2, 1, 2)
    if name == "2x2":
        return Scheme("2x2", 2, 2, 2)
    if name == "nxn":
        if not isinstance(n, int) or not 2 <= n <= MAX_SHARES:
            raise KWError(f"Liczba udziałów n musi być liczbą całkowitą z zakresu 2..{MAX_SHARES}.")
        bh, bw = block_shape(1 << (n - 1))
        return Scheme("nxn", n, bh, bw)
    raise KWError(f"Nieznany schemat '{name}'. Dostępne: {', '.join(SCHEMES)}.")


# ---------------------------------------------------------------- macierze bazowe
def basis_matrices(s: Scheme) -> tuple[np.ndarray, np.ndarray]:
    """Zwraca (B0, B1) – macierze bazowe n×m dla piksela białego i czarnego.

    Udziały dla piksela powstają przez losową permutację kolumn macierzy bazowej;
    wiersz i trafia do udziału i.  Zbiory M0/M1 z materiałów to wszystkie takie permutacje.
    """
    if s.name == "1x2":
        # M0 = {[0 1;0 1], [1 0;1 0]},  M1 = {[1 0;0 1], [0 1;1 0]}
        return np.array([[0, 1], [0, 1]], bool), np.array([[0, 1], [1, 0]], bool)
    if s.name == "2x2":
        # 2 z 4 subpikseli czarne; biały: te same wzory, czarny: wzory dopełniające
        return (np.array([[1, 1, 0, 0], [1, 1, 0, 0]], bool),
                np.array([[1, 1, 0, 0], [0, 0, 1, 1]], bool))
    # (n,n) Naor–Shamir: kolumny = wszystkie wektory n-bitowe parzystej / nieparzystej wagi
    cols = np.array(list(itertools.product((0, 1), repeat=s.n)), bool)
    even = cols[cols.sum(1) % 2 == 0].T
    odd = cols[cols.sum(1) % 2 == 1].T
    return even, odd


def share_patterns(s: Scheme) -> np.ndarray:
    """Zbiór wszystkich możliwych wzorów bloku jednego udziału.

    W każdym schemacie każdy wiersz macierzy bazowej ma dokładnie m/2 jedynek, więc
    po losowej permutacji kolumn udział może przyjąć każdy z C(m, m/2) wzorów.
    """
    return np.array([[i in c for i in range(s.m)]
                     for c in itertools.combinations(range(s.m), s.m // 2)], bool)


# ---------------------------------------------------------------- wejście / wyjście
def load_image(path: str | Path) -> Image.Image:
    p = Path(path)
    if not p.is_file():
        raise KWError(f"Plik nie istnieje: {p}")
    try:
        img = Image.open(p)
        img.load()
    except Exception as e:  # noqa: BLE001 – każdy błąd odczytu zgłaszamy czytelnie
        raise KWError(f"Nie można odczytać obrazu '{p.name}' ({e.__class__.__name__}). "
                      "Obsługiwane formaty: PNG, BMP, GIF, JPG, TIFF, PBM/PGM/PPM.") from e
    if img.width * img.height > MAX_INPUT_PIXELS:
        raise KWError(f"Obraz {img.width}×{img.height} jest za duży "
                      f"(maks. {MAX_INPUT_PIXELS:,} pikseli).".replace(",", " "))
    return img


def otsu_threshold(gray: np.ndarray) -> int:
    hist = np.bincount(gray.ravel(), minlength=256).astype(float)
    total = hist.sum()
    w0 = np.cumsum(hist)
    mu = np.cumsum(hist * np.arange(256))
    w1 = total - w0
    with np.errstate(divide="ignore", invalid="ignore"):
        between = (mu[-1] * w0 / total - mu) ** 2 / (w0 * w1)
    between[~np.isfinite(between)] = 0
    return int(np.argmax(between))


def to_binary(img: Image.Image, method: str = "otsu", threshold: int = 128) -> np.ndarray:
    """Obraz (dowolny tryb, także kolorowy) → tablica bool (True = czarny).

    method: "otsu" (próg automatyczny), "staly" (próg `threshold`), "dither" (Floyd–Steinberg).
    Przezroczystość traktowana jest jako biel.
    """
    if method not in ("otsu", "staly", "dither"):
        raise KWError(f"Nieznana metoda binaryzacji '{method}' (dostępne: otsu, staly, dither).")
    if not 0 <= threshold <= 255:
        raise KWError("Próg binaryzacji musi być z zakresu 0..255.")
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, rgba)
    if img.mode == "1":
        return ~np.array(img, bool)
    gray = img.convert("L")
    if method == "dither":
        return ~np.array(gray.convert("1", dither=Image.Dither.FLOYDSTEINBERG), bool)
    g = np.array(gray, np.uint8)
    if method == "otsu":
        threshold = otsu_threshold(g)
    return g <= threshold


def to_image(a: np.ndarray) -> Image.Image:
    """Tablica bool (True = czarny) → obraz 1-bitowy PIL."""
    return Image.fromarray(~a)  # PIL '1': True = biały


def to_transparent(a: np.ndarray) -> Image.Image:
    """Udział jako „folia”: czarne subpiksele nieprzezroczyste, białe przezroczyste."""
    rgba = np.zeros(a.shape + (4,), np.uint8)
    rgba[a, 3] = 255
    return Image.fromarray(rgba, "RGBA")


def load_share(path: str | Path) -> np.ndarray:
    """Wczytuje udział zapisany jako PNG 1-bitowy lub jako przezroczysta folia (RGBA)."""
    p = Path(path)
    if not p.is_file():
        raise KWError(f"Plik udziału nie istnieje: {p}")
    try:
        img = Image.open(p)
        img.load()
    except Exception as e:  # noqa: BLE001
        raise KWError(f"Nie można odczytać udziału '{p.name}' ({e.__class__.__name__}).") from e
    if img.mode == "RGBA":            # folia przezroczysta
        return np.array(img)[..., 3] >= 128
    return ~np.array(img.convert("1", dither=Image.Dither.NONE), bool)


# ---------------------------------------------------------------- podział i składanie
def split(secret: np.ndarray, scheme: Scheme, seed: int | None = None) -> list[np.ndarray]:
    """Dzieli obraz binarny na scheme.n udziałów (każdy o rozmiarze H·bh × W·bw)."""
    secret = np.asarray(secret, bool)
    if secret.ndim != 2 or secret.size == 0:
        raise KWError("Sekret musi być niepustym obrazem dwuwymiarowym.")
    h, w = secret.shape
    if h * w * scheme.m > MAX_OUTPUT_PIXELS:
        raise KWError(f"Udział miałby {h * w * scheme.m:,} subpikseli (limit {MAX_OUTPUT_PIXELS:,}). "
                      "Zmniejsz obraz lub liczbę udziałów.".replace(",", " "))
    rng = _rng(seed)
    b0, b1 = basis_matrices(scheme)
    flat = secret.ravel()
    # macierz bazowa dla każdego piksela: (P, n, m)
    base = np.where(flat[:, None, None], b1[None], b0[None])
    # niezależna, jednostajnie losowa permutacja kolumn dla każdego piksela
    perm = np.argsort(rng.random((flat.size, scheme.m)), axis=1)
    rows = np.take_along_axis(base, perm[:, None, :], axis=2)          # (P, n, m)
    shares = []
    for i in range(scheme.n):
        blk = rows[:, i, :].reshape(h, w, scheme.bh, scheme.bw)
        shares.append(blk.transpose(0, 2, 1, 3).reshape(h * scheme.bh, w * scheme.bw))
    return shares


def stack(shares: list[np.ndarray]) -> np.ndarray:
    """Nałożenie udziałów (folii) – suma logiczna OR."""
    if len(shares) < 2:
        raise KWError("Do złożenia potrzebne są co najmniej 2 udziały.")
    shape = shares[0].shape
    for k, s in enumerate(shares[1:], 2):
        if s.shape != shape:
            raise KWError(f"Udział nr {k} ma rozmiar {s.shape[1]}×{s.shape[0]}, "
                          f"a udział nr 1 {shape[1]}×{shape[0]} – udziały nie pasują do siebie.")
    out = np.zeros(shape, bool)
    for s in shares:
        out |= s
    return out


def blocks_of(a: np.ndarray, bh: int, bw: int) -> np.ndarray:
    """(H·bh, W·bw) → (H, W, bh·bw) – subpiksele pogrupowane po pikselach."""
    H, W = a.shape[0] // bh, a.shape[1] // bw
    return a[:H * bh, :W * bw].reshape(H, bh, W, bw).transpose(0, 2, 1, 3).reshape(H, W, bh * bw)


def reduce_noise(stacked: np.ndarray, scheme: Scheme) -> np.ndarray:
    """Redukcja zaszumienia: blok całkowicie czarny → czarny piksel, w p.p. biały.

    Odtwarza dokładnie sekret w oryginalnym rozmiarze (usuwa też zniekształcenie formatu).
    """
    return blocks_of(stacked, scheme.bh, scheme.bw).all(axis=2)


def correct_aspect(stacked: np.ndarray, scheme: Scheme) -> np.ndarray:
    """Korekcja formatu bez usuwania szumu: blok → średnia szarość (0..255, 0 = czarny)."""
    frac = blocks_of(stacked, scheme.bh, scheme.bw).mean(axis=2)
    return np.round(255 * (1 - frac)).astype(np.uint8)


def guess_scheme(shares: list[np.ndarray]) -> Scheme | None:
    """Rozpoznaje schemat po liczbie udziałów i strukturze bloków (każdy blok udziału
    ma dokładnie m/2 czarnych subpikseli).  Dla 2 udziałów najpierw sprawdzany jest 1×2 –
    udział 2×2 prawie na pewno nie spełnia warunku dla bloków 1×2."""
    n = len(shares)
    if not 2 <= n <= MAX_SHARES:
        return None
    candidates = [make_scheme("1x2"), make_scheme("2x2")] if n == 2 else [make_scheme("nxn", n)]
    h, w = shares[0].shape
    for s in candidates:
        if h % s.bh or w % s.bw:
            continue
        if np.all(blocks_of(shares[0], s.bh, s.bw).sum(axis=2) == s.m // 2):
            return s
    return None
