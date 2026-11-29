"""
Testy aplikacji StegoLab: przygotowanie danych testowych, weryfikacja poprawności
(osadzenie → zapis → odczyt), jakość obrazu (MSE, PSNR), obsługa błędów, steganaliza
(atak chi-kwadrat), odporność LSB i patchwork na kompresję JPEG i szum.

Uruchomienie:  python testy.py
Wyniki:        dane_testowe/      – obrazy testowe (BMP) i pliki z wiadomościami
               wyniki/testy.md    – raport z tabelami
               wyniki/*.png       – wykresy i ilustracje do sprawozdania (matplotlib)
               wyniki/obrazy/     – przykładowe steganogramy (BMP)
"""
from __future__ import annotations

import hashlib
import io
import math
import os
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from scipy.stats import chi2

import stego as S

try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

ROOT = Path(__file__).parent
DANE = ROOT / "dane_testowe"
OUT = ROOT / "wyniki"
OBRAZY = OUT / "obrazy"
PASSWORD = "Tajne-Haslo-2026"
REPORT: list[str] = []
FAILS: list[str] = []


def md(line: str = "") -> None:
    REPORT.append(line)
    if line.startswith("#"):
        REPORT.append("")


def table(header: list[str], rows: list[list]) -> None:
    md("| " + " | ".join(header) + " |")
    md("|" + "|".join("---" for _ in header) + "|")
    for r in rows:
        md("| " + " | ".join(str(x) for x in r) + " |")
    md()


def check(cond: bool, name: str) -> str:
    if not cond:
        FAILS.append(name)
    return "OK" if cond else "**BŁĄD**"


# --------------------------------------------------------------------------- #
#  Dane testowe
# --------------------------------------------------------------------------- #
def make_scene(n: int = 512, seed: int = 7) -> np.ndarray:
    """Syntetyczny „krajobraz” z szumem sensora – zastępuje fotografię."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n].astype(np.float64) / n
    img = np.zeros((n, n, 3))
    sky = np.stack([90 + 80 * y, 140 + 70 * y, 230 - 30 * y], -1)
    img[:] = sky
    sun = (x - 0.75) ** 2 + (y - 0.2) ** 2 < 0.006
    img[sun] = [255, 230, 120]
    ridge = 0.55 + 0.08 * np.sin(9 * x) + 0.04 * np.sin(23 * x + 1)
    mount = y > ridge
    img[mount] = np.stack([70 + 40 * y, 80 + 30 * y, 95 + 20 * y], -1)[mount]
    grass = y > 0.78 + 0.02 * np.sin(30 * x)
    tex = rng.normal(0, 18, (n, n))
    img[grass] = np.stack([40 + 30 * y + tex, 120 + 40 * y + tex, 30 + tex * 0.5], -1)[grass]
    lake = ((x - 0.3) / 0.22) ** 2 + ((y - 0.9) / 0.06) ** 2 < 1
    img[lake] = [40, 90, 160]
    img += rng.normal(0, 3, img.shape)                     # szum sensora
    return np.clip(np.round(img), 0, 255).astype(np.uint8)


def make_test_data() -> dict[str, Path]:
    DANE.mkdir(exist_ok=True)
    scene = make_scene()
    n = 512
    y, x = np.mgrid[0:n, 0:n]
    grad = np.stack([x * 255 // (n - 1), y * 255 // (n - 1), (x + y) * 255 // (2 * n - 2)], -1).astype(np.uint8)
    noise = np.random.default_rng(3).integers(0, 256, (n, n, 3), dtype=np.uint8)
    files = {
        "scena.bmp": scene,
        "gradient.bmp": grad,
        "szum.bmp": noise,
        "maly.bmp": scene[::16, ::16][:32, :32],
    }
    paths = {}
    for name, arr in files.items():
        Image.fromarray(arr).save(DANE / name)
        paths[name] = DANE / name
    Image.fromarray(scene).convert("L").save(DANE / "szary.bmp")
    paths["szary.bmp"] = DANE / "szary.bmp"
    (DANE / "wiadomosc.txt").write_text(
        "Litwo! Ojczyzno moja! ty jesteś jak zdrowie.\nZażółć gęślą jaźń – ZAŻÓŁĆ GĘŚLĄ JAŹŃ. €ß😀\n",
        encoding="utf-8")
    paths["wiadomosc.txt"] = DANE / "wiadomosc.txt"
    (DANE / "losowe.bin").write_bytes(np.random.default_rng(11).bytes(20_000))
    paths["losowe.bin"] = DANE / "losowe.bin"
    return paths


def roundtrip(arr, mode, data, params, password="", filename=None, ext=".bmp"):
    """Osadzenie, zapis do pliku, ponowne wczytanie i odczyt."""
    out = S.lsb_embed(arr, data, params, password, filename)
    path = OBRAZY / f"_tmp{ext}"
    S.save_image(out, mode, path)
    back, _ = S.load_image(path)
    res = S.lsb_extract(back, password)
    path.unlink()
    return out, res


# --------------------------------------------------------------------------- #
#  Testy
# --------------------------------------------------------------------------- #
def test_correctness(paths):
    md("## 1. Poprawność: osadzenie → zapis do pliku → odczyt")
    md("Dla każdego nośnika i zestawu parametrów osadzono losową wiadomość zajmującą ok. 90% "
       "pojemności, zapisano obraz do pliku BMP, wczytano ponownie i odczytano. "
       "Kolumna *zgodność* – porównanie bajt po bajcie z oryginałem (oraz SHA-256).")
    md()
    configs = [
        S.LsbParams((0,), "RGB"),
        S.LsbParams((0,), "RGB", vertical=True),
        S.LsbParams((0,), "B"),
        S.LsbParams((0, 1), "RGB", random_order=True),
        S.LsbParams((0, 1, 2), "RGB", encrypt=True),
        S.LsbParams((0, 1, 2, 3), "RGB", vertical=True, random_order=True, encrypt=True),
        S.LsbParams((2,), "RG"),
        S.LsbParams((7,), "RGB"),
    ]
    rows = []
    rng = np.random.default_rng(5)
    for name in ["scena.bmp", "gradient.bmp", "szum.bmp", "szary.bmp", "maly.bmp"]:
        arr, mode = S.load_image(paths[name])
        for p in configs:
            pw = PASSWORD if (p.encrypt or p.random_order) else ""
            cap = S.capacity_bytes(arr, p)
            size = int(cap * 0.9)
            data = rng.bytes(size)
            t = time.perf_counter()
            out, res = roundtrip(arr, mode, data, p, pw)
            dt = time.perf_counter() - t
            ok = res.data == data and hashlib.sha256(res.data).digest() == hashlib.sha256(data).digest()
            rows.append([name, mode, p.describe(), cap, size, f"{S.psnr(arr, out):.2f}",
                         f"{dt * 1000:.0f}", check(ok, f"poprawność {name} {p.describe()}")])
    table(["nośnik", "tryb", "parametry", "pojemność [B]", "osadzono [B]", "PSNR [dB]", "czas [ms]",
           "zgodność"], rows)
    md("Uwagi: wszystkie nośniki i steganogramy są plikami BMP (24-bitowe RGB, `szary.bmp` – 8-bitowy "
       "w odcieniach szarości). Obraz szary ma jeden kanał L (parametr kanałów jest ignorowany).")
    md()


def test_messages(paths):
    md("## 2. Różne rodzaje wiadomości")
    arr, mode = S.load_image(paths["scena.bmp"])
    pdf = ROOT / "Steganografia.pdf"
    cases = [
        ("pusta wiadomość", b"", None, S.LsbParams()),
        ("1 znak", b"A", None, S.LsbParams()),
        ("tekst z polskimi znakami i emoji (plik wiadomosc.txt)", paths["wiadomosc.txt"].read_bytes(), None,
         S.LsbParams()),
        ("tekst zaszyfrowany + losowa kolejność", paths["wiadomosc.txt"].read_bytes(), None,
         S.LsbParams(random_order=True, encrypt=True)),
        ("plik binarny losowe.bin (20 000 B)", paths["losowe.bin"].read_bytes(), "losowe.bin", S.LsbParams()),
        (f"plik PDF z poleceniem ({pdf.stat().st_size} B), bity 0,1", pdf.read_bytes(), pdf.name,
         S.LsbParams((0, 1))),
    ]
    rows = []
    for title, data, fname, p in cases:
        pw = PASSWORD if (p.encrypt or p.random_order) else ""
        out, res = roundtrip(arr, mode, data, p, pw, fname)
        ok = res.data == data and res.filename == fname and res.is_file == (fname is not None)
        rows.append([title, len(data), res.filename or "(tekst)", hashlib.sha256(res.data).hexdigest()[:16],
                     check(ok, title)])
        if fname == pdf.name:
            S.save_image(out, mode, OBRAZY / "scena_z_pdf.bmp")
            (OBRAZY / "odczytany_Steganografia.pdf").write_bytes(res.data)
    table(["wiadomość", "rozmiar [B]", "typ / nazwa", "SHA-256 odczytu (pocz.)", "wynik"], rows)
    txt = S.lsb_extract(S.lsb_embed(arr, paths["wiadomosc.txt"].read_bytes(), S.LsbParams()))
    md("Odczytany tekst (test 3):")
    md()
    md("```")
    md(txt.text.rstrip())
    md("```")
    md()
    md("Steganogram z ukrytym plikiem PDF: `wyniki/obrazy/scena_z_pdf.bmp`, plik odczytany z obrazu: "
       "`wyniki/obrazy/odczytany_Steganografia.pdf` (identyczny z oryginałem).")
    md()


def test_errors(paths):
    md("## 3. Obsługa błędów i zabezpieczenia")
    arr, mode = S.load_image(paths["scena.bmp"])
    small, _ = S.load_image(paths["maly.bmp"])
    rows = []

    def expect(title, fn, exc=S.StegoError):
        try:
            fn()
        except exc as e:
            rows.append([title, f"odrzucono: *{e}*", check(True, title)])
        else:
            rows.append([title, "nie odrzucono", check(False, title)])

    cap = S.capacity_bytes(arr, S.LsbParams())
    ok_full = S.lsb_extract(S.lsb_embed(arr, b"x" * cap, S.LsbParams())).data == b"x" * cap
    rows.append([f"wiadomość równa pojemności ({cap} B)", "osadzono i odczytano", check(ok_full, "pełna pojemność")])
    expect(f"wiadomość o 1 B za duża ({cap + 1} B)", lambda: S.lsb_embed(arr, b"x" * (cap + 1), S.LsbParams()),
           S.CapacityError)
    expect("plik losowe.bin (20 000 B) w obrazie 32×32",
           lambda: S.lsb_embed(small, paths["losowe.bin"].read_bytes(), S.LsbParams(), filename="losowe.bin"),
           S.CapacityError)
    expect("odczyt z obrazu bez wiadomości", lambda: S.lsb_extract(arr), S.NoMessageError)
    enc = S.lsb_embed(arr, b"tajne", S.LsbParams(encrypt=True), PASSWORD)
    expect("szyfrowanie bez hasła", lambda: S.lsb_embed(arr, b"tajne", S.LsbParams(encrypt=True)))
    expect("odczyt zaszyfrowanej wiadomości bez hasła", lambda: S.lsb_extract(enc))
    expect("odczyt zaszyfrowanej wiadomości złym hasłem", lambda: S.lsb_extract(enc, "zle-haslo"))
    rnd = S.lsb_embed(arr, b"tajne", S.LsbParams(random_order=True), PASSWORD)
    expect("kolejność losowa – złe hasło", lambda: S.lsb_extract(rnd, "zle-haslo"))
    plain = S.lsb_embed(arr, b"wiadomosc testowa " * 50, S.LsbParams())
    expect("modyfikacja 1 bitu obrazu (w obszarze danych)", lambda: _flip_in_payload(plain))
    for ext in (".png", ".jpg", ".tif"):
        expect(f"zapis wyniku do pliku {ext} (format inny niż BMP)",
               lambda ext=ext: S.save_image(plain, mode, OBRAZY / f"x{ext}"))
    for fmt, ext in (("PNG", ".png"), ("JPEG", ".jpg"), ("GIF", ".gif")):
        expect(f"nośnik w formacie {fmt} (plik {ext})", lambda fmt=fmt, ext=ext: _load_foreign(arr, fmt, ext))
    expect("plik PNG z fałszywym rozszerzeniem .bmp", lambda: _load_foreign(arr, "PNG", ".bmp"))
    expect("BMP 8-bitowy z paletą kolorów (tryb P)", lambda: _load_foreign(arr, "BMP", ".bmp", palette=True))
    jpg = io.BytesIO()
    Image.fromarray(plain).save(jpg, "JPEG", quality=95)
    expect("steganogram po kompresji JPEG (q=95)",
           lambda: S.lsb_extract(np.array(Image.open(io.BytesIO(jpg.getvalue())))))
    expect("nieistniejący plik nośnika", lambda: S.load_image(DANE / "brak.bmp"))
    expect("niepoprawny numer bitu (8)", lambda: S.lsb_embed(arr, b"a", S.LsbParams((8,))))
    table(["przypadek", "reakcja programu", "wynik"], rows)


def _load_foreign(arr, fmt, ext, palette=False):
    """Zapisuje obraz tymczasowo w podanym formacie i próbuje wczytać go jako nośnik."""
    path = OBRAZY / f"_obcy{ext}"
    im = Image.fromarray(arr)
    if palette:
        im = im.convert("P", palette=Image.ADAPTIVE)
    im.save(path, fmt)
    try:
        return S.load_image(path)
    finally:
        path.unlink()


def _flip_in_payload(stego_arr):
    t = stego_arr.copy()
    t[0, 150, 1] ^= 1          # piksel 150 – pierwszy obszar danych (nagłówek zajmuje piksele 0..85)
    return S.lsb_extract(t)


def test_quality(paths):
    md("## 4. Jakość steganogramu (zniekształcenia)")
    md("Obraz `scena.bmp` 512×512, wiadomość losowa wypełniająca **100%** pojemności, kanały RGB. "
       "MSE – błąd średniokwadratowy, PSNR = 10·log10(255²/MSE); PSNR > 40 dB uznaje się za "
       "zmianę niezauważalną.")
    md()
    arr, _ = S.load_image(paths["scena.bmp"])
    rng = np.random.default_rng(1)
    rows, xs, ps_low, ps_single = [], [], [], []
    for k in range(1, 9):
        p = S.LsbParams(tuple(range(k)))
        cap = S.capacity_bytes(arr, p)
        out = S.lsb_embed(arr, rng.bytes(cap), p)
        diff = np.abs(out.astype(int) - arr.astype(int))
        ps = S.psnr(arr, out)
        rows.append([f"0..{k - 1}" if k > 1 else "0", cap, f"{cap / 1024:.1f}", f"{S.mse(arr, out):.2f}",
                     f"{ps:.2f}", diff.max(), f"{100 * np.mean(diff > 0):.1f}%"])
        xs.append(k)
        ps_low.append(ps)
        q = S.LsbParams((k - 1,))
        out1 = S.lsb_embed(arr, rng.bytes(S.capacity_bytes(arr, q)), q)
        ps_single.append(S.psnr(arr, out1))
    table(["bity", "pojemność [B]", "[KiB]", "MSE", "PSNR [dB]", "maks. zmiana", "zmienione wartości"], rows)
    md("Tylko jeden bit, ale wyższy (pełna pojemność 98 KiB):")
    md()
    table(["bit", "PSNR [dB]"], [[k, f"{v:.2f}"] for k, v in enumerate(ps_single)])
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(xs, ps_low, "o-", label="bity 0..k−1 (rosnąca pojemność)")
    ax.plot(xs, ps_single, "s--", label="tylko bit k−1 (stała pojemność 98 KiB)")
    ax.axhline(40, color="gray", lw=0.8, ls=":")
    ax.text(8, 41, "40 dB", ha="right", color="gray")
    ax.set_xlabel("k – liczba bitów / numer bitu + 1")
    ax.set_ylabel("PSNR [dB]")
    ax.set_title("Jakość steganogramu przy pełnym wykorzystaniu pojemności")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "psnr_bity.png", dpi=120)
    plt.close(fig)
    md("![PSNR](psnr_bity.png)")
    md()

    # ilustracja: oryginał vs steganogramy
    fig, axes = plt.subplots(2, 4, figsize=(14, 7.4))
    ims = [("oryginał", arr)]
    for k in (1, 2, 4):
        p = S.LsbParams(tuple(range(k)))
        out = S.lsb_embed(arr, rng.bytes(S.capacity_bytes(arr, p)), p)
        S.save_image(out, "RGB", OBRAZY / f"scena_lsb{k}_pelna.bmp")
        ims.append((f"{k} LSB, 100% (PSNR {S.psnr(arr, out):.1f} dB)", out))
    for i, (t, im) in enumerate(ims):
        axes[0, i].imshow(im)
        axes[0, i].set_title(t, fontsize=9)
        d = np.abs(im.astype(int) - arr.astype(int)).sum(-1)
        axes[1, i].imshow(d, cmap="magma", vmin=0, vmax=max(d.max(), 1))
        axes[1, i].set_title(f"|różnica| (maks. {d.max()})", fontsize=9)
    for a in axes.ravel():
        a.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "porownanie_obrazow.png", dpi=100)
    plt.close(fig)
    md("![porównanie](porownanie_obrazow.png)")
    md()
    md("Wycinek 64×64 w powiększeniu (oryginał / 1 LSB / 4 LSB):")
    md()
    crop = lambda im: im[380:444, 100:164]
    o1 = S.lsb_embed(arr, rng.bytes(S.capacity_bytes(arr, S.LsbParams())), S.LsbParams())
    o4 = S.lsb_embed(arr, rng.bytes(S.capacity_bytes(arr, S.LsbParams((0, 1, 2, 3)))), S.LsbParams((0, 1, 2, 3)))
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6))
    for a, (t, im) in zip(axes, [("oryginał", arr), ("1 LSB", o1), ("4 LSB", o4)]):
        a.imshow(crop(im), interpolation="nearest")
        a.set_title(t)
        a.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "powiekszenie.png", dpi=100)
    plt.close(fig)
    md("![powiększenie](powiekszenie.png)")
    md()


def test_placement(paths):
    md("## 5. Sposób umieszczania wiadomości (płaszczyzna bitu 0, kanał R)")
    md("Wiadomość zajmuje 30% pojemności. Biały/czarny = wartość bitu 0. W kolejności "
       "sekwencyjnej widać obszar z „szumem” wiadomości (u góry przy zapisie poziomym, z lewej "
       "przy pionowym); po zaszyfrowaniu bity wiadomości są nieodróżnialne od losowych, a przy "
       "kolejności pseudolosowej są rozproszone po całym obrazie. W lewym górnym rogu "
       "(pierwsze 86 pikseli wiersza 0) zawsze znajduje się nagłówek.")
    md()
    arr, _ = S.load_image(paths["gradient.bmp"])
    text = ("Steganografia - ukrywanie informacji. " * 3000).encode()
    variants = [("oryginał (gradient)", None),
                ("poziomo, jawnie", S.LsbParams()),
                ("pionowo, jawnie", S.LsbParams(vertical=True)),
                ("poziomo, szyfrowane", S.LsbParams(encrypt=True)),
                ("losowo + szyfrowane", S.LsbParams(random_order=True, encrypt=True))]
    fig, axes = plt.subplots(1, 5, figsize=(17, 3.9))
    for a, (t, p) in zip(axes, variants):
        if p is None:
            im = arr
        else:
            cap = S.capacity_bytes(arr, p)
            im = S.lsb_embed(arr, text[: int(cap * 0.3)], p, PASSWORD)
            S.save_image(im, "RGB", OBRAZY / f"gradient_{t.replace(', ', '_').replace(' + ', '_').replace(' ', '_')}.bmp")
        a.imshow(im[:, :, 0] & 1, cmap="gray", interpolation="nearest")
        a.set_title(t)
        a.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / "plaszczyzna_bitowa.png", dpi=100)
    plt.close(fig)
    md("![płaszczyzna](plaszczyzna_bitowa.png)")
    md()


def chi_square_curve(arr: np.ndarray, steps: int = 40) -> tuple[np.ndarray, np.ndarray]:
    """Atak chi-kwadrat (Westfeld, Pfitzmann) na kolejne fragmenty obrazu (wierszami)."""
    vals = arr[:, :, :3].reshape(-1)
    xs, ps = [], []
    for i in range(1, steps + 1):
        part = vals[: len(vals) * i // steps]
        h = np.bincount(part, minlength=256).astype(float)
        even, odd = h[0::2], h[1::2]
        e = (even + odd) / 2
        m = e > 4
        stat = np.sum((even[m] - e[m]) ** 2 / e[m])
        xs.append(100 * i / steps)
        ps.append(1 - chi2.cdf(stat, m.sum() - 1))
    return np.array(xs), np.array(ps)


def test_steganalysis(paths):
    md("## 6. Steganaliza – atak chi-kwadrat")
    md("Zapis do LSB wyrównuje liczności par wartości (2i, 2i+1) w histogramie. Test χ² "
       "(Westfeld–Pfitzmann) liczony dla coraz większej części obrazu (wierszami) daje "
       "prawdopodobieństwo osadzenia p ≈ 1 w obszarze z wiadomością, a p ≈ 0 dla czystego "
       "obrazu. Nośnik: `scena.bmp`.")
    md()
    arr, _ = S.load_image(paths["scena.bmp"])
    rng = np.random.default_rng(9)
    p = S.LsbParams()
    cap = S.capacity_bytes(arr, p)
    cases = [("czysty nośnik", arr),
             ("50% sekwencyjnie", S.lsb_embed(arr, rng.bytes(cap // 2), p)),
             ("50% losowo", S.lsb_embed(arr, rng.bytes(cap // 2), S.LsbParams(random_order=True), PASSWORD)),
             ("100%", S.lsb_embed(arr, rng.bytes(cap), p))]
    fig, ax = plt.subplots(figsize=(7, 4))
    rows = []
    for t, im in cases:
        x, pv = chi_square_curve(im)
        ax.plot(x, pv, label=t, lw=3 if t == "czysty nośnik" else 1.5, ls="--" if "losowo" in t else "-")
        rows.append([t, f"{pv[len(pv) // 4 - 1]:.3f}", f"{pv[len(pv) // 2 - 1]:.3f}", f"{pv[-1]:.3f}"])
    ax.set_xlabel("przeanalizowana część obrazu [%]")
    ax.set_ylabel("p (prawdopodobieństwo osadzenia)")
    ax.set_title("Atak chi-kwadrat na LSB")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "atak_chi2.png", dpi=120)
    plt.close(fig)
    table(["obraz", "p (25% obrazu)", "p (50%)", "p (100%)"], rows)
    md("![chi2](atak_chi2.png)")
    md()


def jpeg(arr: np.ndarray, q: int) -> np.ndarray:
    b = io.BytesIO()
    Image.fromarray(arr).save(b, "JPEG", quality=q)
    return np.array(Image.open(io.BytesIO(b.getvalue())).convert("RGB"))


def test_patchwork(paths):
    md("## 7. Algorytm patchwork")
    arr, _ = S.load_image(paths["scena.bmp"])
    key, ident = "klucz-patchwork", b"PUT!"
    rows = []
    for delta in (1, 2, 3, 5):
        w = S.patchwork_embed(arr, key, delta, ident)
        r = S.patchwork_detect(w, key, len(ident))
        rows.append([delta, f"{S.psnr(arr, w):.2f}", r.pairs_per_group, f"{r.mean_diff:.2f}", f"{r.z:.1f}",
                     "tak" if r.present else "nie", r.data.decode(errors="replace"),
                     check(r.present and r.data == ident, f"patchwork δ={delta}") if delta >= 2 else "—"])
    md("Obraz `scena.bmp`, klucz tekstowy, identyfikator 4 B (`PUT!`) = 32 bity + 1 grupa obecności, "
       "33 grupy × k par pikseli.")
    md()
    table(["δ", "PSNR [dB]", "k par/grupę", "S = śr(a−b)", "z", "wykryto", "odczytany ID", "test"], rows)

    w = S.patchwork_embed(arr, key, 3, ident)
    S.save_image(w, "RGB", OBRAZY / "scena_patchwork.bmp")
    attacks = [("bez ataku", w, arr),
               ("JPEG q=90", jpeg(w, 90), jpeg(arr, 90)),
               ("JPEG q=75", jpeg(w, 75), jpeg(arr, 75)),
               ("JPEG q=50", jpeg(w, 50), jpeg(arr, 50)),
               ("JPEG q=30", jpeg(w, 30), jpeg(arr, 30)),
               ("szum gaussowski σ=5",
                np.clip(w + np.random.default_rng(1).normal(0, 5, w.shape), 0, 255).astype(np.uint8),
                np.clip(arr + np.random.default_rng(1).normal(0, 5, w.shape), 0, 255).astype(np.uint8))]
    rows = []
    lsb_stego = S.lsb_embed(arr, ident * 100, S.LsbParams())
    for t, im, clean in attacks:
        r = S.patchwork_detect(im, key, len(ident))
        r0 = S.patchwork_detect(clean, key, len(ident))
        ber = np.mean(r.bits != np.unpackbits(np.frombuffer(ident, np.uint8)))
        if t == "bez ataku":
            lsb_res = "OK"
        elif t.startswith("JPEG"):
            try:
                S.lsb_extract(jpeg(lsb_stego, int(t.split("=")[1])))
                lsb_res = "odczytano"
            except S.StegoError:
                lsb_res = "zniszczona"
        else:
            noisy = np.clip(lsb_stego + np.random.default_rng(1).normal(0, 5, w.shape), 0, 255).astype(np.uint8)
            try:
                S.lsb_extract(noisy)
                lsb_res = "odczytano"
            except S.StegoError:
                lsb_res = "zniszczona"
        rows.append([t, f"{r.z:.1f}", "tak" if r.present else "nie", f"{r0.z:.1f}",
                     r.data.decode(errors="replace"), f"{100 * ber:.0f}%", lsb_res])
    md("### Odporność na ataki (δ = 3) w porównaniu z LSB")
    md()
    table(["atak", "z (ze znakiem)", "wykryto", "z (obraz bez znaku)", "odczytany ID", "BER ID",
           "wiadomość LSB"], rows)

    zs_wrong = [S.patchwork_detect(w, f"zly-klucz-{i}").z for i in range(300)]
    zs_clean = [S.patchwork_detect(arr, f"klucz-{i}").z for i in range(300)]
    z_ok = S.patchwork_detect(w, key).z
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(zs_clean, bins=30, alpha=0.6, label="obraz bez znaku (300 kluczy)")
    ax.hist(zs_wrong, bins=30, alpha=0.6, label="obraz ze znakiem, zły klucz (300)")
    ax.axvline(z_ok, color="red", lw=2, label=f"obraz ze znakiem, dobry klucz (z={z_ok:.1f})")
    ax.axvline(4, color="gray", ls=":", label="próg z = 4")
    ax.set_xlabel("statystyka z")
    ax.set_ylabel("liczba prób")
    ax.set_title("Patchwork – rozkład statystyki detekcji")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "patchwork_z.png", dpi=120)
    plt.close(fig)
    fp = sum(z > 4 for z in zs_clean + zs_wrong)
    check(fp == 0, "patchwork fałszywe alarmy")
    md(f"Fałszywe alarmy (z > 4) dla 600 prób bez znaku lub ze złym kluczem: **{fp}**; "
       f"zakres z: {min(zs_clean + zs_wrong):.2f} … {max(zs_clean + zs_wrong):.2f}.")
    md()
    md("![patchwork](patchwork_z.png)")
    md()


def test_cli(paths):
    md("## 8. Test aplikacji (wiersz poleceń)")
    import subprocess
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    stego_bmp = OBRAZY / "cli_scena_stego.bmp"
    cmds = [
        ["pojemnosc", str(paths["scena.bmp"]), "--bity", "0,1"],
        ["ukryj", str(paths["scena.bmp"]), str(stego_bmp), "--plik", str(paths["wiadomosc.txt"]),
         "--bity", "0", "--losowo", "--szyfruj", "--haslo", PASSWORD],
        ["odczytaj", str(stego_bmp), "--haslo", PASSWORD, "--zapisz", str(OBRAZY / "cli_odczyt.txt")],
        ["odczytaj", str(stego_bmp), "--haslo", "zle"],
        ["pw-oznacz", str(paths["scena.bmp"]), str(OBRAZY / "cli_pw.bmp"), "--klucz", "K", "--id", "PUT!"],
        ["pw-wykryj", str(OBRAZY / "cli_pw.bmp"), "--klucz", "K", "--dl-id", "4"],
        ["pw-wykryj", str(paths["scena.bmp"]), "--klucz", "K"],
        ["ukryj", str(OUT / "psnr_bity.png"), str(OBRAZY / "x.bmp"), "--tekst", "test"],
        ["ukryj", str(paths["scena.bmp"]), str(OBRAZY / "x.png"), "--tekst", "test"],
    ]
    import re
    md("```")
    for c in cmds:
        r = subprocess.run([sys.executable, str(ROOT / "aplikacja.py"), *c], capture_output=True, text=True,
                           encoding="utf-8", env=env)
        shown = [Path(x).relative_to(ROOT).as_posix() if os.path.isabs(x) else x for x in c]
        md("> python aplikacja.py " + " ".join(shown))
        out = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr).replace(str(ROOT) + os.sep, "")
        md(out.rstrip().replace("\\", "/"))
        md()
    md("```")
    ok = (OBRAZY / "cli_odczyt.txt").read_bytes() == paths["wiadomosc.txt"].read_bytes()
    md(f"Plik odczytany przez aplikację jest identyczny z `wiadomosc.txt`: {check(ok, 'CLI odczyt')}")
    md()


def main():
    OUT.mkdir(exist_ok=True)
    OBRAZY.mkdir(exist_ok=True)
    paths = make_test_data()
    md("# Wyniki testów – StegoLab (LSB i patchwork)")
    md()
    md("Wygenerowano automatycznie skryptem `testy.py`. Dane testowe: katalog `dane_testowe/`.")
    md()
    rows = []
    for name, p in paths.items():
        if p.suffix in (".txt", ".bin"):
            rows.append([name, "-", "-", p.stat().st_size])
        else:
            im = Image.open(p)
            rows.append([name, f"{im.width}×{im.height}", im.mode, p.stat().st_size])
    table(["plik", "wymiary", "tryb", "rozmiar [B]"], rows)
    for t in (test_correctness, test_messages, test_errors, test_quality, test_placement,
              test_steganalysis, test_patchwork, test_cli):
        t0 = time.perf_counter()
        t(paths)
        print(f"{t.__name__}: {time.perf_counter() - t0:.1f} s")
    md("## Podsumowanie")
    md()
    md(f"Liczba niepowodzeń: **{len(FAILS)}**" + ("" if not FAILS else " – " + "; ".join(FAILS)))
    text = ("\n".join(REPORT) + "\n").replace(str(ROOT) + os.sep, "")
    (OUT / "testy.md").write_text(text, encoding="utf-8")
    print("Niepowodzenia:", FAILS or "brak")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
