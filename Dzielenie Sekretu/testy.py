"""
testy.py – testy implementacji kryptografii wizualnej i generowanie wyników do sprawozdania.

Tworzy:
  obrazy/                obrazy testowe (sekret „L” z przykładu, napis, obraz kolorowy)
  wyniki/*.png           udziały, nałożenia, zestawienia (rysunki do sprawozdania)
  wyniki/testy.md        raport z wynikami testów (poprawność, bezpieczeństwo, kontrast,
                         obsługa błędów, wydajność)

Uruchomienie:  python testy.py
"""
from __future__ import annotations

import itertools
import subprocess
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402
from scipy.stats import chi2_contingency  # noqa: E402

import kw  # noqa: E402

HERE = Path(__file__).parent
IMG = HERE / "obrazy"
OUT = HERE / "wyniki"
SEED = 2026
report: list[str] = []
failures: list[str] = []


def md(*lines: str):
    report.extend(lines)


def check(cond: bool, what: str) -> str:
    if not cond:
        failures.append(what)
    return "✅" if cond else "❌"


# ====================================================================== obrazy testowe
def font(size: int, bold=True):
    for name in (("arialbd.ttf", "arial.ttf") if bold else ("arial.ttf",)):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def make_test_images():
    IMG.mkdir(exist_ok=True)
    # 1. litera „L” 3×4 z pliku wizualna_przykład.pdf
    L = np.array([[1, 0, 0], [1, 0, 0], [1, 0, 0], [1, 1, 1]], bool)
    kw.to_image(L).save(IMG / "L.png")
    # 2. napis – czarno-biały
    im = Image.new("1", (300, 110), 1)
    d = ImageDraw.Draw(im)
    d.text((150, 32), "KRYPTOGRAFIA", font=font(34), fill=0, anchor="mm")
    d.text((150, 78), "WIZUALNA", font=font(34), fill=0, anchor="mm")
    im.save(IMG / "sekret_tekst.png")
    # 3. obraz kolorowy: gradient, figury, napis
    w, h = 240, 160
    y, x = np.mgrid[0:h, 0:w]
    rgb = np.stack([200 + 55 * x / w, 180 + 60 * y / h, 255 - 40 * x / w], -1).astype(np.uint8)
    im = Image.fromarray(rgb)
    d = ImageDraw.Draw(im)
    d.ellipse((15, 20, 105, 110), fill=(200, 30, 30))
    d.rectangle((130, 25, 220, 75), fill=(20, 90, 200))
    d.polygon([(150, 140), (225, 140), (188, 85)], fill=(30, 150, 60))
    d.text((60, 140), "PUT", font=font(30), fill=(60, 20, 90), anchor="mm")
    im.save(IMG / "kolorowy.png")
    # 4. obraz w skali szarości (gradient radialny + napis) – do porównania binaryzacji
    r = np.hypot(x - w / 2, y - h / 2) / np.hypot(w / 2, h / 2)
    g = Image.fromarray((255 * r).clip(0, 255).astype(np.uint8))
    ImageDraw.Draw(g).text((w / 2, h / 2), "KW", font=font(60), fill=255, anchor="mm")
    g.save(IMG / "szary.png")


# ====================================================================== rysunki
def show(ax, a, title):
    if a.dtype == bool:
        ax.imshow(a, cmap="gray_r", vmin=0, vmax=1, interpolation="nearest")
    else:
        ax.imshow(a, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
    ax.set_title(title, fontsize=9)
    ax.set_xticks([])
    ax.set_yticks([])


def panel(items, path, cols=None, size=3.2, suptitle=None):
    """Zestawienie obrazów; szerokość komórki proporcjonalna do szerokości obrazu."""
    cols = cols or len(items)
    rows = (len(items) + cols - 1) // cols
    aspect = max(a.shape[0] / a.shape[1] for a, _ in items)
    fig, axes = plt.subplots(rows, cols, figsize=(size * cols, rows * (size * aspect + 0.45) + 0.5),
                             squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, (a, t) in zip(axes.ravel(), items):
        ax.axis("on")
        show(ax, a, t)
    if suptitle:
        fig.suptitle(suptitle, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def grid_figure(items, path, suptitle):
    """Powiększenie małych obrazów z siatką subpikseli (przykład „L”)."""
    fig, axes = plt.subplots(1, len(items), figsize=(2.6 * len(items), 3.2),
                             gridspec_kw={"width_ratios": [a.shape[1] for a, _ in items]})
    for ax, (a, t) in zip(axes, items):
        show(ax, a, t)
        ax.set_xticks(np.arange(-.5, a.shape[1], 1), minor=True)
        ax.set_yticks(np.arange(-.5, a.shape[0], 1), minor=True)
        ax.grid(which="minor", color="#888", lw=0.6)
        ax.tick_params(which="minor", length=0)
    fig.suptitle(suptitle, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def save_png(a, name, scale=1):
    im = kw.to_image(a)
    if scale > 1:
        im = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
    im.save(OUT / name)


# ====================================================================== testy
def t1_example_L():
    md("## T1. Przykład z materiałów – litera „L” (3×4 piksele)", "")
    L = kw.to_binary(Image.open(IMG / "L.png"))
    for name in ("1x2", "2x2"):
        s = kw.make_scheme(name)
        sh = kw.split(L, s, seed=SEED)
        st = kw.stack(sh)
        rec = kw.reduce_noise(st, s)
        grid_figure([(L, "sekret"), (sh[0], "udział 1"), (sh[1], "udział 2"), (st, "nałożenie"),
                     (rec, "po redukcji")], OUT / f"T1_L_{name}.png", f"Litera L – schemat {name}")
        md(f"Schemat **{name}**: udział {sh[0].shape[1]}×{sh[0].shape[0]}, "
           f"rekonstrukcja po redukcji = sekret: {check(np.array_equal(rec, L), f'T1 {name}')}", "",
           f"![L {name}](T1_L_{name}.png)", "")


def full_demo(name, n, src, tag, save_individual=True):
    s = kw.make_scheme(name, n)
    secret = kw.to_binary(kw.load_image(src))
    sh = kw.split(secret, s, seed=SEED)
    st = kw.stack(sh)
    rec = kw.reduce_noise(st, s)
    if save_individual:
        save_png(secret, f"{tag}_sekret.png")
        for i, a in enumerate(sh, 1):
            save_png(a, f"{tag}_udzial{i}.png")
        save_png(st, f"{tag}_nalozenie.png")
        save_png(rec, f"{tag}_redukcja.png")
    return s, secret, sh, st, rec


def t2_basic():
    md("## T2. Wersja najprostsza – schemat 1×2, 2 udziały (zadanie 1)", "",
       "Obraz `obrazy/sekret_tekst.png` (300×110, czarno-biały). Udziały mają rozmiar 600×110 – "
       "obraz jest rozciągnięty 2× w poziomie (brak korekcji formatu), a białe tło po nałożeniu "
       "jest szare (zaszumienie pozostawione).", "")
    s, secret, sh, st, rec = full_demo("1x2", 2, IMG / "sekret_tekst.png", "T2_1x2")
    panel([(secret, "sekret 300×110"), (sh[0], "udział 1 (600×110)"), (sh[1], "udział 2 (600×110)"),
           (st, "udział 1 + udział 2 (OR)")], OUT / "T2_1x2_zestawienie.png", cols=2, size=4.4,
          suptitle="Schemat 1×2 – wersja najprostsza")
    exact = np.array_equal(rec, secret)
    b = kw.blocks_of(st, 1, 2).sum(2)
    md("| Sprawdzenie | Wynik |", "|---|---|",
       f"| piksel czarny → po nałożeniu oba subpiksele czarne | {check(np.all(b[secret] == 2), 'T2 czarne')} |",
       f"| piksel biały → po nałożeniu dokładnie 1 z 2 subpikseli czarny | {check(np.all(b[~secret] == 1), 'T2 białe')} |",
       f"| redukcja szumu odtwarza sekret bit w bit | {check(exact, 'T2 redukcja')} |",
       f"| każdy blok udziału ma dokładnie 1 czarny subpiksel | "
       f"{check(all(np.all(kw.blocks_of(a, 1, 2).sum(2) == 1) for a in sh), 'T2 wzory')} |", "",
       "![1x2](T2_1x2_zestawienie.png)", "",
       "Pliki pojedyncze: `T2_1x2_sekret.png`, `T2_1x2_udzial1.png`, `T2_1x2_udzial2.png`, "
       "`T2_1x2_nalozenie.png`, `T2_1x2_redukcja.png`.", "")


def t3_2x2():
    md("## T3. Rozszerzenie – schemat 2×2 (korekcja zniekształcenia formatu)", "")
    s, secret, sh, st, rec = full_demo("2x2", 2, IMG / "sekret_tekst.png", "T3_2x2")
    panel([(secret, "sekret 300×110"), (sh[0], "udział 1 (600×220)"), (sh[1], "udział 2 (600×220)"),
           (st, "nałożenie (OR)"), (kw.correct_aspect(st, s), "nałożenie zmniejszone 2× (szarość bloku)"),
           (rec, "redukcja zaszumienia")], OUT / "T3_2x2_zestawienie.png", cols=3, size=4.0,
          suptitle="Schemat 2×2 – proporcje zachowane")
    b = kw.blocks_of(st, 2, 2).sum(2)
    md("| Sprawdzenie | Wynik |", "|---|---|",
       f"| piksel czarny → 4/4 subpiksele czarne | {check(np.all(b[secret] == 4), 'T3 czarne')} |",
       f"| piksel biały → 2/4 subpiksele czarne | {check(np.all(b[~secret] == 2), 'T3 białe')} |",
       f"| redukcja szumu odtwarza sekret | {check(np.array_equal(rec, secret), 'T3 redukcja')} |",
       f"| użyto wszystkich 6 wzorów 2×2 | "
       f"{check(len(np.unique(kw.blocks_of(sh[0], 2, 2).reshape(-1, 4), axis=0)) == 6, 'T3 6 wzorów')} |", "",
       "![2x2](T3_2x2_zestawienie.png)", "")


def t4_nn():
    md("## T4. Rozszerzenie – schemat (n, n) dla n = 3 i 4 udziałów", "")
    for n in (3, 4):
        s, secret, sh, st, rec = full_demo("nxn", n, IMG / "sekret_tekst.png", f"T4_{n}x{n}")
        partial = kw.stack(sh[:-1])
        items = [(a, f"udział {i}") for i, a in enumerate(sh, 1)]
        items += [(partial, f"nałożenie {n - 1} z {n} udziałów"), (st, f"nałożenie {n} z {n}"),
                  (rec, "redukcja zaszumienia")]
        panel(items, OUT / f"T4_{n}x{n}_zestawienie.png", cols=n if n > 3 else 3, size=3.6,
              suptitle=f"Schemat ({n},{n}): blok {s.bh}×{s.bw}, m = {s.m}")
        b = kw.blocks_of(st, s.bh, s.bw).sum(2)
        bp = kw.blocks_of(partial, s.bh, s.bw).sum(2)
        # n-1 udziałów: rozkład liczby czarnych subpikseli identyczny dla bieli i czerni
        hw = np.bincount(bp[~secret], minlength=s.m + 1) / (~secret).sum()
        hb = np.bincount(bp[secret], minlength=s.m + 1) / secret.sum()
        md(f"**n = {n}** (blok {s.bh}×{s.bw}, udział {sh[0].shape[1]}×{sh[0].shape[0]}):", "",
           "| Sprawdzenie | Wynik |", "|---|---|",
           f"| wszystkie {n}: czarny → {s.m}/{s.m}, biały → {s.m - 1}/{s.m} czarnych subpikseli | "
           f"{check(np.all(b[secret] == s.m) and np.all(b[~secret] == s.m - 1), f'T4 n={n}')} |",
           f"| redukcja szumu odtwarza sekret | {check(np.array_equal(rec, secret), f'T4 red n={n}')} |",
           f"| {n - 1} udziały: liczba czarnych subpikseli w bloku – piksel biały: "
           f"{sorted(set(bp[~secret].ravel().tolist()))}, czarny: {sorted(set(bp[secret].ravel().tolist()))} "
           f"(z {s.m}) | {check(np.array_equal(hw, hb), f'T4 rozklad n={n}')} |",
           f"| {n - 1} udziały po „redukcji” – identyczne dla bieli i czerni (nic nie widać) | "
           f"{check(np.all(kw.reduce_noise(partial, s) == kw.reduce_noise(partial, s).flat[0]), f'T4 n-1 n={n}')} |",
           "", f"![{n}x{n}](T4_{n}x{n}_zestawienie.png)", "")


def t5_color():
    md("## T5. Rozszerzenie – obrazy kolorowe i w skali szarości (progowanie)", "")
    for src, tag in ((IMG / "kolorowy.png", "kolorowy"), (IMG / "szary.png", "szary")):
        img = kw.load_image(src)
        g = np.array(img.convert("L"))
        thr = kw.otsu_threshold(g)
        bo = kw.to_binary(img, "otsu")
        bs = kw.to_binary(img, "staly", 100)
        bd = kw.to_binary(img, "dither")
        s = kw.make_scheme("2x2")
        sh = kw.split(bo, s, seed=SEED)
        st = kw.stack(sh)
        shd = kw.split(bd, s, seed=SEED)
        std = kw.stack(shd)
        fig, axes = plt.subplots(2, 4, figsize=(13, 5.6))
        axes[0, 0].imshow(img.convert("RGB"))
        axes[0, 0].set_title(f"oryginał ({img.mode})", fontsize=9)
        axes[0, 0].set_xticks([]), axes[0, 0].set_yticks([])
        show(axes[0, 1], bo, f"próg Otsu = {thr}")
        show(axes[0, 2], bs, "próg stały = 100")
        show(axes[0, 3], bd, "dithering Floyda–Steinberga")
        show(axes[1, 0], sh[0], "udział 1 (Otsu, 2×2)")
        show(axes[1, 1], st, "nałożenie (Otsu)")
        show(axes[1, 2], kw.reduce_noise(st, s), "redukcja szumu (Otsu)")
        show(axes[1, 3], kw.correct_aspect(std, s), "nałożenie (dithering), zmniejszone 2×")
        fig.tight_layout()
        fig.savefig(OUT / f"T5_{tag}.png", dpi=130)
        plt.close(fig)
        md(f"`obrazy/{src.name}` – próg Otsu = {thr}; rekonstrukcja (Otsu) = sekret binarny: "
           f"{check(np.array_equal(kw.reduce_noise(st, s), bo), f'T5 {tag}')}, (dithering): "
           f"{check(np.array_equal(kw.reduce_noise(std, s), bd), f'T5 {tag} dither')}", "",
           f"![{tag}](T5_{tag}.png)", "")


def t6_security():
    md("## T6. Bezpieczeństwo – czy pojedynczy udział (lub n−1 udziałów) coś ujawnia?", "",
       "Dla każdego schematu sekret = `sekret_tekst.png`. Dla każdego udziału (i każdego zbioru "
       "n−1 udziałów) budujemy tablicę kontyngencji *kolor piksela sekretu × wzór bloku* i "
       "wykonujemy test χ² niezależności. Duże p (> 0,05) = brak podstaw do odrzucenia "
       "niezależności. Dodatkowo: odsetek czarnych subpikseli udziału w obszarze białym i czarnym "
       "sekretu oraz korelacja rozmytego udziału z sekretem. Dla porównania ten sam test dla "
       "**nałożenia wszystkich udziałów** (tam zależność musi być).", "",
       "| Schemat | Analizowane | Liczba wzorów | χ² | p | % czarnych (biały / czarny obszar) | korelacja |",
       "|---|---|---:|---:|---:|---|---:|")
    secret = kw.to_binary(kw.load_image(IMG / "sekret_tekst.png"))
    for name, n in (("1x2", 2), ("2x2", 2), ("nxn", 3), ("nxn", 4)):
        s = kw.make_scheme(name, n)
        sh = kw.split(secret, s, seed=SEED)
        label = name if name != "nxn" else f"({n},{n})"
        subsets = [(f"udział {i + 1}", [sh[i]]) for i in range(n)]
        if n > 2:
            subsets += [(f"udziały {'+'.join(str(k + 1) for k in c)} (razem)", [sh[k] for k in c])
                        for c in itertools.combinations(range(n), n - 1)]
        subsets.append((f"**wszystkie {n} (nałożenie)**", sh))
        for what, group in subsets:
            if "nałożenie" in what:
                blocks = kw.blocks_of(kw.stack(group), s.bh, s.bw).reshape(secret.size, -1)
                dens_src = kw.stack(group)
            else:
                blocks = np.concatenate([kw.blocks_of(a, s.bh, s.bw).reshape(secret.size, -1)
                                         for a in group], axis=1)
                dens_src = group[0]
            keys = np.unique(blocks, axis=0, return_inverse=True)[1].ravel()
            table = np.zeros((2, keys.max() + 1))
            np.add.at(table, (secret.ravel().astype(int), keys), 1)
            table = table[:, table.sum(0) > 0]
            if table.shape[1] > 1:
                chi2, p, _, _ = chi2_contingency(table)
            else:
                chi2, p = 0.0, 1.0
            dens = kw.blocks_of(dens_src, s.bh, s.bw).mean(2)
            blur = np.array(Image.fromarray((dens * 255).astype(np.uint8))
                            .filter(ImageFilter.BoxBlur(3)), float)
            corr = np.corrcoef(blur.ravel(), secret.ravel())[0, 1] if blur.std() > 0 else None
            secure = "nałożenie" not in what
            ok = check(p > 0.001, f"T6 {label} {what}") if secure else check(p < 1e-6, f"T6 {label} nałożenie")
            md(f"| {label} | {what} | {table.shape[1]} | {chi2:.1f} | {p:.3g} {ok} | "
               f"{100 * dens[~secret].mean():.1f} / {100 * dens[secret].mean():.1f} | "
               f"{'0 (gęstość stała)' if corr is None else f'{corr:+.3f}'} |")
    md("")
    # rysunek: udziały rozmyte (tak jak widziałoby je oko z daleka)
    s = kw.make_scheme("2x2")
    sh = kw.split(secret, s, seed=SEED)
    st = kw.stack(sh)
    blur = lambda a: np.array(kw.to_image(a).convert("L").filter(ImageFilter.GaussianBlur(3)))  # noqa: E731
    other = kw.split(kw.to_binary(kw.load_image(IMG / "L.png").resize(secret.shape[::-1])), s, seed=1)
    panel([(sh[0], "udział 1"), (blur(sh[0]), "udział 1 rozmyty (σ=3)"),
           (sh[1], "udział 2"), (blur(sh[1]), "udział 2 rozmyty (σ=3)"),
           (st, "udział 1 + udział 2"), (blur(st), "nałożenie rozmyte (σ=3)"),
           (kw.stack([sh[0], kw.split(np.zeros_like(secret), s)[1]]), "udział 1 + obcy udział"),
           (kw.stack([sh[0], np.roll(sh[1], 2, axis=1)]), "udział 1 + udział 2 przesunięty o 1 piksel")],
          OUT / "T6_bezpieczenstwo.png", cols=2, size=4.4,
          suptitle="Pojedyncze udziały nie zawierają informacji (schemat 2×2)")
    del other
    # różne uruchomienia → różne udziały
    a1 = kw.split(secret, s)
    a2 = kw.split(secret, s)
    diff = (a1[0] != a2[0]).mean()
    mixed = kw.reduce_noise(kw.stack([a1[0], a2[1]]), s)
    q = mixed.mean()                       # odsetek pikseli „czarnych” w wyniku
    w = (~secret).mean()
    expected = w * (1 - q) + (1 - w) * q   # zgodność dla wyniku niezależnego od sekretu
    md("![bezpieczenstwo](T6_bezpieczenstwo.png)", "",
       f"Dwa podziały tego samego obrazu (bez ziarna) – udziały 1 różnią się w {100 * diff:.1f}% "
       f"subpikseli {check(0.3 < diff < 0.7, 'T6 losowosc')}; udział 1 z podziału A + udział 2 z "
       f"podziału B daje po redukcji zgodność z sekretem tylko {100 * (mixed == secret).mean():.1f}% "
       f"– tyle, ile dałby obraz niezależny od sekretu ({100 * expected:.1f}%) "
       f"{check(abs((mixed == secret).mean() - expected) < 0.02, 'T6 obcy udzial')}.", "")


def t7_contrast():
    md("## T7. Kontrast i rozszerzenie pikseli (współczynnik ekspansji m)", "",
       "Kontrast α = (h − l)/m, gdzie h, l – liczba czarnych subpikseli po nałożeniu dla piksela "
       "czarnego i białego.", "",
       "| Schemat | n | blok | m | rozmiar udziału (sekret 300×110) | l (biały) | h (czarny) | α | zniekształcenie |",
       "|---|---:|---|---:|---|---:|---:|---:|---|")
    secret = kw.to_binary(kw.load_image(IMG / "sekret_tekst.png"))
    for name, n in (("1x2", 2), ("2x2", 2), ("nxn", 3), ("nxn", 4), ("nxn", 5), ("nxn", 6)):
        s = kw.make_scheme(name, n)
        sh = kw.split(secret, s, seed=SEED)
        b = kw.blocks_of(kw.stack(sh), s.bh, s.bw).sum(2)
        lo, hi = int(b[~secret].max()), int(b[secret].min())
        dist = "2× poziomo" if s.bw != s.bh else "brak"
        md(f"| {name if name != 'nxn' else 'nxn'} | {n} | {s.bh}×{s.bw} | {s.m} | "
           f"{sh[0].shape[1]}×{sh[0].shape[0]} | {lo} | {hi} | {(hi - lo) / s.m:.3f} | {dist} |")
    md("")


def t8_errors():
    md("## T8. Obsługa błędów (interfejs wiersza poleceń)", "", "| Polecenie | Kod | Komunikat |",
       "|---|---:|---|")
    bad = HERE / "obrazy" / "_uszkodzony.png"
    bad.write_bytes(b"to nie jest PNG")
    small = OUT / "_maly_udzial.png"
    kw.to_image(np.zeros((5, 5), bool)).save(small)
    cases = [
        ["podziel", "nie_ma_takiego.png"],
        ["podziel", str(bad)],
        ["podziel", "obrazy/L.png", "-s", "nxn", "-n", "12"],
        ["podziel", "obrazy/L.png", "-b", "staly", "-p", "300"],
        ["zloz", "wyniki/T2_1x2_udzial1.png"],
        ["zloz", "wyniki/T2_1x2_udzial1.png", str(small)],
        ["zloz", "wyniki/T2_1x2_udzial1.png", "wyniki/T3_2x2_udzial1.png", "--redukcja"],
    ]
    for c in cases:
        r = subprocess.run([sys.executable, "aplikacja.py", *c], cwd=HERE, capture_output=True,
                           text=True, encoding="utf-8")
        msg = (r.stderr.strip().splitlines() or [""])[-1].replace("|", "\\|")
        cmd = " ".join(Path(x).name if ("\\" in x or "/" in x) else x for x in c)
        md(f"| `{cmd}` | {r.returncode} {check(r.returncode != 0, 'T8 ' + cmd)} | {msg} |")
    bad.unlink()
    small.unlink()
    md("")
    # poprawne wywołania CLI (podział + złożenie z redukcją)
    tmp = OUT / "cli"
    r1 = subprocess.run([sys.executable, "aplikacja.py", "podziel", "obrazy/sekret_tekst.png", "-s", "2x2",
                         "-o", str(tmp), "--folie"], cwd=HERE, capture_output=True, text=True, encoding="utf-8")
    r2 = subprocess.run([sys.executable, "aplikacja.py", "zloz", str(tmp / "sekret_tekst_2x2_udzial1_folia.png"),
                         str(tmp / "sekret_tekst_2x2_udzial2.png"), "-o", str(tmp / "zlozone_cli.png"),
                         "--redukcja"], cwd=HERE, capture_output=True, text=True, encoding="utf-8")
    ok = r1.returncode == 0 and r2.returncode == 0 and np.array_equal(
        kw.load_share(tmp / "zlozone_cli.png"), kw.to_binary(Image.open(IMG / "sekret_tekst.png")))
    md("Poprawne wywołania (katalog `wyniki/cli/`):", "", "```",
       "> python aplikacja.py podziel obrazy/sekret_tekst.png -s 2x2 -o wyniki/cli --folie",
       *[ln.replace(str(HERE) + "\\", "") for ln in r1.stdout.strip().splitlines()],
       "> python aplikacja.py zloz wyniki/cli/sekret_tekst_2x2_udzial1_folia.png "
       "wyniki/cli/sekret_tekst_2x2_udzial2.png -o wyniki/cli/zlozone_cli.png --redukcja",
       *[ln.replace(str(HERE) + "\\", "") for ln in r2.stdout.strip().splitlines()], "```", "",
       f"Złożenie folii z udziałem PNG + redukcja = sekret: {check(ok, 'T8 cli')}", "")


def t9_perf():
    md("## T9. Wydajność (obraz losowy 1000×1000, najlepszy z 3 pomiarów)", "",
       "| Schemat | podział [s] | nałożenie + redukcja [s] | rozmiar udziału |", "|---|---:|---:|---|")
    secret = np.random.default_rng(0).random((1000, 1000)) < 0.5
    for name, n in (("1x2", 2), ("2x2", 2), ("nxn", 3), ("nxn", 4)):
        s = kw.make_scheme(name, n)
        ts, tj = [], []
        for _ in range(3):
            t = time.perf_counter()
            sh = kw.split(secret, s)
            ts.append(time.perf_counter() - t)
            t = time.perf_counter()
            rec = kw.reduce_noise(kw.stack(sh), s)
            tj.append(time.perf_counter() - t)
        assert np.array_equal(rec, secret)
        md(f"| {name if name != 'nxn' else f'({n},{n})'} | {min(ts):.3f} | {min(tj):.3f} | "
           f"{sh[0].shape[1]}×{sh[0].shape[0]} |")
    md("")


def main():
    OUT.mkdir(exist_ok=True)
    make_test_images()
    md("# Kryptografia wizualna – wyniki testów", "",
       "Wygenerowano skryptem `testy.py`. Konwencja na rysunkach: czarny = 1, biały = 0. "
       f"Do rysunków użyto stałego ziarna RNG ({SEED}) dla powtarzalności; aplikacja domyślnie "
       "losuje ziarno z systemowego CSPRNG.", "")
    for t in (t1_example_L, t2_basic, t3_2x2, t4_nn, t5_color, t6_security, t7_contrast, t8_errors, t9_perf):
        print("…", t.__name__)
        t()
    md("## Podsumowanie", "",
       "Wszystkie sprawdzenia zaliczone ✅" if not failures else "Niezaliczone: " + ", ".join(failures))
    (OUT / "testy.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("Niezaliczone:", failures or "brak")
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    sys.exit(main())
