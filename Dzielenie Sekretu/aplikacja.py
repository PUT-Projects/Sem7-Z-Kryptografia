"""
KryptoWizja – aplikacja do kryptografii wizualnej (podział obrazu na udziały i ich składanie).

Uruchomienie:
    python aplikacja.py                       # interfejs graficzny (Tkinter)
    python aplikacja.py info                  # opis algorytmu i pomoc (INFO)
    python aplikacja.py podziel OBRAZ [-s 1x2|2x2|nxn] [-n N] [-b otsu|staly|dither]
                                  [-p PROG] [-o KATALOG] [--folie]
    python aplikacja.py zloz UDZIAL1 UDZIAL2 [...] [-o WYNIK.png] [--redukcja]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import kw

APP_NAME = "KryptoWizja"
APP_VERSION = "1.0"
AUTHOR = "Mateusz Chlebosz"
COURSE = "Kryptografia – ćwiczenie „Kryptografia wizualna”, PUT, sem. 7"

INFO_TEXT = f"""\
{APP_NAME} {APP_VERSION}
Autor: {AUTHOR}
{COURSE}

OPIS ALGORYTMU (schemat Naora–Shamira, Eurocrypt '94)
Każdy piksel czarno-białego obrazu z tajną wiadomością zostaje zastąpiony
blokiem subpikseli – osobnym w każdym udziale.  Dla 2 udziałów i 2 subpikseli
(wersja najprostsza, schemat 1x2):
  • losujemy wzór udziału 1:  [■□] lub [□■]  (prawdopodobieństwo 1/2),
  • piksel BIAŁY  → udział 2 = ten sam wzór     → po nałożeniu [■□]  (szary),
  • piksel CZARNY → udział 2 = wzór przeciwny  → po nałożeniu [■■]  (czarny).
Macierze: M0 = {{[0 1;0 1], [1 0;1 0]}},  M1 = {{[1 0;0 1], [0 1;1 0]}}  (1 = czarny).
Pojedynczy udział jest ciągiem losowych wzorów – każdy wzór występuje z
prawdopodobieństwem 1/2 niezależnie od sekretu, więc nie ujawnia on niczego.
Nałożenie folii (suma logiczna OR) odsłania obraz: czarne piksele są czarne,
białe – szare (50% czarnych subpikseli).  Wersja 1x2 rozciąga obraz 2× w poziomie.

ROZSZERZENIA
  • 2x2  – blok 2×2, 6 wzorów po 2 czarne subpiksele: brak zniekształcenia formatu.
  • nxn  – schemat (n,n), n = 2..{kw.MAX_SHARES}: m = 2^(n-1) subpikseli; wzory to kolumny
           parzystej (biały) / nieparzystej (czarny) wagi; dowolne n-1 udziałów nic nie mówi.
  • redukcja zaszumienia – po złożeniu: blok w całości czarny → czarny, inaczej biały
           (odtwarza dokładnie sekret w pierwotnym rozmiarze).
  • obrazy kolorowe/szare – binaryzacja: próg Otsu, próg stały albo dithering F–S.

DANE
  Wejście:  obraz PNG/BMP/GIF/JPG/TIFF/PBM (dowolne kolory; przezroczystość = biel),
            maks. {str(kw.MAX_INPUT_PIXELS // 1_000_000) + ' mln'} pikseli.
  Wyjście:  n udziałów PNG 1-bitowych (H·bh × W·bw), opcjonalnie folie RGBA
            (białe = przezroczyste) do nakładania w programie graficznym,
            obraz binarny sekretu, złożenie, złożenie po redukcji szumu.
  Rozmiar:  1x2: 2W×H, 2x2: 2W×2H, nxn: blok 1×2, 2×2, 2×4, 4×4, 4×8 … (n = 2..6).

POMOC
  GUI: zakładka „Podział” – Wczytaj obraz → wybierz schemat i binaryzację →
       „Podziel” → „Zapisz udziały”.  Zakładka „Składanie” – „Dodaj udziały”
       (min. 2 pliki o tym samym rozmiarze) → „Nałóż” (opcjonalnie redukcja).
  CLI: python aplikacja.py --help
"""


# ====================================================================== logika wspólna
def do_split(path: str, scheme: str, n: int, method: str, threshold: int, seed=None):
    img = kw.load_image(path)
    secret = kw.to_binary(img, method, threshold)
    s = kw.make_scheme(scheme, n)
    shares = kw.split(secret, s, seed)
    return secret, s, shares


def save_shares(outdir: Path, stem: str, secret, s: kw.Scheme, shares, transparent: bool):
    outdir.mkdir(parents=True, exist_ok=True)
    tag = f"{s.name}" if s.name != "nxn" else f"{s.n}x{s.n}"
    saved = [outdir / f"{stem}_sekret_binarny.png"]
    kw.to_image(secret).save(saved[0])
    for i, sh in enumerate(shares, 1):
        p = outdir / f"{stem}_{tag}_udzial{i}.png"
        kw.to_image(sh).save(p)
        saved.append(p)
        if transparent:
            p = outdir / f"{stem}_{tag}_udzial{i}_folia.png"
            kw.to_transparent(sh).save(p)
            saved.append(p)
    st = kw.stack(shares)
    p = outdir / f"{stem}_{tag}_nalozenie.png"
    kw.to_image(st).save(p)
    saved.append(p)
    p = outdir / f"{stem}_{tag}_nalozenie_redukcja.png"
    kw.to_image(kw.reduce_noise(st, s)).save(p)
    saved.append(p)
    return saved


# ====================================================================== CLI
def cli(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="aplikacja.py",
                                 description=f"{APP_NAME} – kryptografia wizualna. Autor: {AUTHOR}.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info", help="opis algorytmu, specyfikacja i pomoc")
    p = sub.add_parser("podziel", help="podział obrazu na udziały")
    p.add_argument("obraz")
    p.add_argument("-s", "--schemat", choices=kw.SCHEMES, default="1x2")
    p.add_argument("-n", type=int, default=2, help="liczba udziałów (tylko schemat nxn)")
    p.add_argument("-b", "--binaryzacja", choices=("otsu", "staly", "dither"), default="otsu")
    p.add_argument("-p", "--prog", type=int, default=128, help="próg 0..255 (binaryzacja staly)")
    p.add_argument("-o", "--katalog", default="udzialy")
    p.add_argument("--folie", action="store_true", help="zapisz też udziały jako przezroczyste folie")
    p.add_argument("--ziarno", type=int, default=None, help="ziarno RNG (tylko do testów!)")
    z = sub.add_parser("zloz", help="nałożenie udziałów")
    z.add_argument("udzialy", nargs="+")
    z.add_argument("-o", "--wynik", default="zlozenie.png")
    z.add_argument("--redukcja", action="store_true", help="redukcja zaszumienia (wymaga rozpoznania schematu)")
    a = ap.parse_args(argv)

    try:
        if a.cmd == "info":
            print(INFO_TEXT)
        elif a.cmd == "podziel":
            secret, s, shares = do_split(a.obraz, a.schemat, a.n, a.binaryzacja, a.prog, a.ziarno)
            files = save_shares(Path(a.katalog), Path(a.obraz).stem, secret, s, shares, a.folie)
            print(f"Sekret {secret.shape[1]}×{secret.shape[0]}, {s.describe()}; "
                  f"udział {shares[0].shape[1]}×{shares[0].shape[0]}.")
            for f in files:
                print("  zapisano:", f)
        else:
            shares = [kw.load_share(f) for f in a.udzialy]
            st = kw.stack(shares)
            if a.redukcja:
                s = kw.guess_scheme(shares)
                if s is None:
                    raise kw.KWError("Nie rozpoznano schematu udziałów – redukcja niemożliwa.")
                st = kw.reduce_noise(st, s)
                print("Rozpoznano", s.describe())
            kw.to_image(st).save(a.wynik)
            print(f"Złożono {len(shares)} udziały → {a.wynik} ({st.shape[1]}×{st.shape[0]})")
    except kw.KWError as e:
        print("BŁĄD:", e, file=sys.stderr)
        return 1
    except OSError as e:
        print("BŁĄD zapisu/odczytu:", e, file=sys.stderr)
        return 1
    return 0


# ====================================================================== GUI
def gui(run: bool = True):
    """Tworzy okno aplikacji; run=False zwraca obiekt okna bez pętli zdarzeń (testy)."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from PIL import ImageTk

    PREVIEW = 300      # maks. szerokość podglądu [px]
    PREVIEW_H = 220    # maks. wysokość podglądu [px]

    class App(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title(f"{APP_NAME} {APP_VERSION} – kryptografia wizualna  |  autor: {AUTHOR}")
            self.geometry("1380x700")
            self.minsize(980, 620)
            self.report_callback_exception = self._on_error
            self.img_path: Path | None = None
            self.secret = self.scheme = self.shares = None
            self.join_files: list[Path] = []
            self._photos: list = []

            self.status = tk.StringVar(value="Wczytaj obraz z tajną wiadomością (zakładka „Podział obrazu”).")
            ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w").pack(side="bottom", fill="x")
            nb = ttk.Notebook(self)
            nb.pack(fill="both", expand=True, padx=6, pady=6)
            self.tab_split = ttk.Frame(nb)
            self.tab_join = ttk.Frame(nb)
            self.tab_info = ttk.Frame(nb)
            nb.add(self.tab_split, text="  Podział obrazu  ")
            nb.add(self.tab_join, text="  Składanie udziałów  ")
            nb.add(self.tab_info, text="  INFO / Pomoc  ")
            self._build_split()
            self._build_join()
            self._build_info()

        # ------------------------------------------------------------ pomocnicze
        def _on_error(self, exc, val, tb):
            if isinstance(val, kw.KWError):
                messagebox.showerror("Błąd danych", str(val))
            else:
                messagebox.showerror("Nieoczekiwany błąd", f"{exc.__name__}: {val}")
            self.status.set("Błąd: " + str(val))

        def _show(self, label: tk.Label, arr_or_img, title: str):
            img = kw.to_image(arr_or_img) if isinstance(arr_or_img, np.ndarray) else arr_or_img
            img = img.convert("L")
            scale = min(PREVIEW / img.width, PREVIEW_H / img.height)
            # NEAREST dla powiększenia (ostre subpiksele), LANCZOS dla zmniejszenia
            res = Image.Resampling.NEAREST if scale >= 1 else Image.Resampling.LANCZOS
            img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), res)
            ph = ImageTk.PhotoImage(img)
            self._photos.append(ph)
            label.configure(image=ph, text=title, compound="top")

        def _gallery(self, parent, titles):
            frame = ttk.Frame(parent)
            frame.pack(fill="both", expand=True, padx=4, pady=4)
            labels = []
            for i, t in enumerate(titles):
                # komórka o stałym rozmiarze (piksele), w niej etykieta z obrazem i podpisem
                cell = tk.Frame(frame, width=PREVIEW + 16, height=PREVIEW_H + 34, bd=1, relief="groove")
                cell.grid(row=i // 4, column=i % 4, padx=4, pady=4)
                cell.pack_propagate(False)
                lb = tk.Label(cell, text=t, compound="top")
                lb.pack(expand=True)
                labels.append(lb)
            return labels

        # ------------------------------------------------------------ zakładka Podział
        def _build_split(self):
            bar = ttk.Frame(self.tab_split)
            bar.pack(fill="x", padx=6, pady=6)
            ttk.Button(bar, text="Wczytaj obraz…", command=self.load_image).pack(side="left")
            ttk.Label(bar, text="  Schemat:").pack(side="left")
            self.v_scheme = tk.StringVar(value="1x2")
            for val, txt in (("1x2", "1×2 (najprostszy)"), ("2x2", "2×2"), ("nxn", "(n,n)")):
                ttk.Radiobutton(bar, text=txt, value=val, variable=self.v_scheme).pack(side="left")
            ttk.Label(bar, text=" n =").pack(side="left")
            self.v_n = tk.IntVar(value=3)
            ttk.Spinbox(bar, from_=2, to=kw.MAX_SHARES, width=3, textvariable=self.v_n).pack(side="left")
            bar = ttk.Frame(self.tab_split)
            bar.pack(fill="x", padx=6)
            ttk.Label(bar, text="Binaryzacja (obrazy szare/kolorowe):").pack(side="left")
            self.v_bin = tk.StringVar(value="otsu")
            ttk.Combobox(bar, textvariable=self.v_bin, values=("otsu", "staly", "dither"),
                         width=7, state="readonly").pack(side="left")
            ttk.Label(bar, text=" próg:").pack(side="left")
            self.v_thr = tk.IntVar(value=128)
            ttk.Spinbox(bar, from_=0, to=255, width=4, textvariable=self.v_thr).pack(side="left")
            ttk.Button(bar, text="Podziel", command=self.do_split).pack(side="left", padx=8)
            self.v_foil = tk.BooleanVar(value=False)
            ttk.Checkbutton(bar, text="zapisz też folie RGBA", variable=self.v_foil).pack(side="left")
            ttk.Button(bar, text="Zapisz udziały…", command=self.save).pack(side="left", padx=6)
            self.split_labels = self._gallery(self.tab_split,
                                              ["Obraz wejściowy", "Sekret (binarny)", "Udział 1", "Udział 2",
                                               "Nałożenie (OR)", "Po redukcji szumu", "", ""])

        def load_image(self):
            f = filedialog.askopenfilename(title="Obraz z tajną wiadomością", filetypes=[
                ("Obrazy", "*.png *.bmp *.gif *.jpg *.jpeg *.tif *.tiff *.pbm *.pgm *.ppm"),
                ("Wszystkie pliki", "*.*")])
            if f:
                self.open_image(Path(f))

        def open_image(self, path: Path):
            img = kw.load_image(path)
            self.img_path = path
            self.secret = self.shares = None
            for lb in self.split_labels:
                lb.configure(image="", text="")
            self._show(self.split_labels[0], img, f"Obraz wejściowy {img.width}×{img.height}")
            self.status.set(f"Wczytano {path.name} ({img.width}×{img.height}, tryb {img.mode}). "
                            "Wybierz schemat i kliknij „Podziel”.")

        def do_split(self):
            if self.img_path is None:
                raise kw.KWError("Najpierw wczytaj obraz z tajną wiadomością.")
            try:
                n, thr = int(self.v_n.get()), int(self.v_thr.get())
            except (tk.TclError, ValueError):
                raise kw.KWError("Liczba udziałów i próg muszą być liczbami całkowitymi.") from None
            self.secret, self.scheme, self.shares = do_split(
                str(self.img_path), self.v_scheme.get(), n, self.v_bin.get(), thr)
            st = kw.stack(self.shares)
            views = [(self.secret, f"Sekret (binarny) {self.secret.shape[1]}×{self.secret.shape[0]}")]
            for i, sh in enumerate(self.shares[:4], 1):
                views.append((sh, f"Udział {i}  {sh.shape[1]}×{sh.shape[0]}"))
            if len(self.shares) >= 3:
                views.append((kw.stack(self.shares[:-1]), f"Nałożenie {len(self.shares) - 1} z {len(self.shares)}"))
            views += [(st, "Nałożenie wszystkich (OR)"), (kw.reduce_noise(st, self.scheme), "Po redukcji szumu")]
            for lb in self.split_labels[1:]:
                lb.configure(image="", text="")
            for lb, (a, t) in zip(self.split_labels[1:], views[:7]):
                self._show(lb, a, t)
            self.status.set(f"Podzielono: {self.scheme.describe()}. "
                            f"Zgodność złożenia po redukcji z sekretem: "
                            f"{'TAK' if np.array_equal(kw.reduce_noise(st, self.scheme), self.secret) else 'NIE'}.")

        def save(self):
            if self.shares is None:
                raise kw.KWError("Brak udziałów – najpierw kliknij „Podziel”.")
            d = filedialog.askdirectory(title="Katalog na udziały")
            if d:
                files = save_shares(Path(d), self.img_path.stem, self.secret, self.scheme,
                                    self.shares, self.v_foil.get())
                messagebox.showinfo("Zapisano", "\n".join(str(f) for f in files))
                self.status.set(f"Zapisano {len(files)} plików w {d}")

        # ------------------------------------------------------------ zakładka Składanie
        def _build_join(self):
            bar = ttk.Frame(self.tab_join)
            bar.pack(fill="x", padx=6, pady=6)
            ttk.Button(bar, text="Dodaj udziały…", command=self.add_shares).pack(side="left")
            ttk.Button(bar, text="Wyczyść listę", command=self.clear_shares).pack(side="left", padx=4)
            self.v_red = tk.BooleanVar(value=False)
            ttk.Checkbutton(bar, text="redukcja zaszumienia", variable=self.v_red).pack(side="left", padx=8)
            ttk.Button(bar, text="Nałóż", command=self.do_join).pack(side="left")
            ttk.Button(bar, text="Zapisz wynik…", command=self.save_join).pack(side="left", padx=6)
            self.v_files = tk.StringVar(value="(brak udziałów)")
            ttk.Label(self.tab_join, textvariable=self.v_files, anchor="w").pack(fill="x", padx=8)
            self.join_labels = self._gallery(self.tab_join, ["Udział 1", "Udział 2", "", "Wynik"])
            self.join_result = None

        def add_shares(self):
            fs = filedialog.askopenfilenames(title="Udziały (PNG)", filetypes=[("PNG", "*.png"),
                                                                              ("Wszystkie", "*.*")])
            self.join_files += [Path(f) for f in fs]
            self.v_files.set("Udziały: " + ", ".join(p.name for p in self.join_files))

        def clear_shares(self):
            self.join_files.clear()
            self.join_result = None
            self.v_files.set("(brak udziałów)")
            for lb in self.join_labels:
                lb.configure(image="", text="")

        def do_join(self):
            shares = [kw.load_share(p) for p in self.join_files]
            st = kw.stack(shares)
            info = f"Złożono {len(shares)} udziały ({st.shape[1]}×{st.shape[0]})"
            if self.v_red.get():
                s = kw.guess_scheme(shares)
                if s is None:
                    raise kw.KWError("Nie rozpoznano schematu – redukcja zaszumienia niemożliwa.")
                st = kw.reduce_noise(st, s)
                info += f"; redukcja szumu ({s.describe()})"
            self.join_result = st
            for lb in self.join_labels:
                lb.configure(image="", text="")
            for lb, (k, sh) in zip(self.join_labels[:3], enumerate(shares, 1)):
                self._show(lb, sh, f"Udział {k}")
            self._show(self.join_labels[3], st, "Wynik nałożenia")
            self.status.set(info)

        def save_join(self):
            if self.join_result is None:
                raise kw.KWError("Brak wyniku – najpierw kliknij „Nałóż”.")
            f = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
            if f:
                kw.to_image(self.join_result).save(f)
                self.status.set(f"Zapisano {f}")

        # ------------------------------------------------------------ zakładka INFO
        def _build_info(self):
            txt = tk.Text(self.tab_info, wrap="word", font=("Consolas", 10), padx=10, pady=10)
            txt.insert("1.0", INFO_TEXT)
            txt.configure(state="disabled")
            sb = ttk.Scrollbar(self.tab_info, command=txt.yview)
            txt.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
            txt.pack(fill="both", expand=True)

    app = App()
    if run:
        app.mainloop()
    return app


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    if len(sys.argv) > 1:
        sys.exit(cli(sys.argv[1:]))
    gui()
