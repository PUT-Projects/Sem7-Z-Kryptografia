"""
Zadanie 1: pomiar czasu szyfrowania/deszyfrowania AES-128 dla 3 rozmiarów plików
we wszystkich trybach dostępnych w bibliotece `cryptography` oraz (dla porównania)
we własnych implementacjach trybów z pliku tryby.py.

Uruchomienie:  python zad1_pomiar_czasu.py [rozmiary_w_MB ...]   (domyślnie 1 10 50)
Wyniki:        wyniki/zad1_czasy.csv, wyniki/zad1_czasy.md, wyniki/zad1_czasy.png
"""
from __future__ import annotations

import csv
import os
import sys
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

import tryby

OUT = Path(__file__).parent / "wyniki"
KEY = bytes(range(16))            # AES-128
KEY_XTS = bytes(range(32))        # XTS używa dwóch kluczy -> 2 x 128 bitów
IV = bytes(range(16, 32))
NONCE_GCM = bytes(12)
REPEATS = 3

LIB_MODES = {
    "ECB":  lambda: (KEY, modes.ECB()),
    "CBC":  lambda: (KEY, modes.CBC(IV)),
    "CFB":  lambda: (KEY, modes.CFB(IV)),
    "CFB8": lambda: (KEY, modes.CFB8(IV)),
    "OFB":  lambda: (KEY, modes.OFB(IV)),
    "CTR":  lambda: (KEY, modes.CTR(IV)),
    "GCM":  lambda: (KEY, modes.GCM(NONCE_GCM)),
    "XTS":  lambda: (KEY_XTS, modes.XTS(IV)),
}


def best_time(fn, repeats=REPEATS):
    best, res = float("inf"), None
    for _ in range(repeats):
        t = time.perf_counter()
        res = fn()
        best = min(best, time.perf_counter() - t)
    return best, res


SECTOR = 4096  # XTS: szyfrowanie "sektorami", tweak = numer sektora (jak w szyfrowaniu dysków)


def xts(data, decrypt=False):
    alg = algorithms.AES(KEY_XTS)
    out = []
    for n, i in enumerate(range(0, len(data), SECTOR)):
        c = Cipher(alg, modes.XTS(n.to_bytes(16, "little")))
        op = c.decryptor() if decrypt else c.encryptor()
        out.append(op.update(data[i:i + SECTOR]) + op.finalize())
    return b"".join(out)


def lib_encrypt(name, data):
    if name == "XTS":
        return xts(data), None
    key, mode = LIB_MODES[name]()
    enc = Cipher(algorithms.AES(key), mode).encryptor()
    ct = enc.update(data) + enc.finalize()
    tag = getattr(enc, "tag", None)
    return ct, tag


def lib_decrypt(name, ct, tag):
    if name == "XTS":
        return xts(ct, decrypt=True)
    key, mode = LIB_MODES[name]()
    if name == "GCM":
        mode = modes.GCM(NONCE_GCM, tag)
    dec = Cipher(algorithms.AES(key), mode).decryptor()
    return dec.update(ct) + dec.finalize()


def main():
    sizes_mb = [int(x) for x in sys.argv[1:]] or [1, 10, 50]
    OUT.mkdir(exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for mb in sizes_mb:
            path = Path(tmp) / f"plik_{mb}MB.bin"
            path.write_bytes(os.urandom(mb * 1024 * 1024))  # długość = wielokrotność 16 B
            data = path.read_bytes()
            print(f"\n=== Plik {mb} MB ===")

            for name in LIB_MODES:
                te, (ct, tag) = best_time(lambda: lib_encrypt(name, data))
                td, pt = best_time(lambda: lib_decrypt(name, ct, tag))
                assert pt == data, name
                rows.append(("biblioteka", name, mb, te, td))
                print(f"  [lib ] {name:5s} szyfr. {te*1000:9.2f} ms   deszyfr. {td*1000:9.2f} ms")

            for name, cls in tryby.MODES.items():
                m = cls(KEY, None if name == "ECB" else IV, padding="NONE")
                rep = 1 if name == "CBC" else REPEATS  # pętle w Pythonie są wolne
                te, ct = best_time(lambda: m.encrypt_raw(data), rep)
                td, pt = best_time(lambda: m.decrypt_raw(ct), rep)
                assert pt == data, name
                rows.append(("własna", name, mb, te, td))
                print(f"  [wł. ] {name:5s} szyfr. {te*1000:9.2f} ms   deszyfr. {td*1000:9.2f} ms")

    with open(OUT / "zad1_czasy.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["implementacja", "tryb", "rozmiar_MB", "szyfrowanie_s", "deszyfrowanie_s"])
        w.writerows(rows)

    # tabela Markdown
    lines = ["| Implementacja | Tryb | " + " | ".join(f"{mb} MB szyfr. [ms] | {mb} MB deszyfr. [ms]" for mb in sizes_mb) + " |",
             "|---|---|" + "---:|---:|" * len(sizes_mb)]
    keys = list(dict.fromkeys((r[0], r[1]) for r in rows))
    for impl, mode in keys:
        cells = []
        for mb in sizes_mb:
            r = next(r for r in rows if r[:3] == (impl, mode, mb))
            cells += [f"{r[3]*1000:.2f}", f"{r[4]*1000:.2f}"]
        lines.append(f"| {impl} | {mode} | " + " | ".join(cells) + " |")
    # przepustowość dla największego pliku
    big = sizes_mb[-1]
    lines += ["", f"Przepustowość dla pliku {big} MB [MB/s]:", "",
              "| Implementacja | Tryb | szyfrowanie | deszyfrowanie |", "|---|---|---:|---:|"]
    for impl, mode in keys:
        r = next(r for r in rows if r[:3] == (impl, mode, big))
        lines.append(f"| {impl} | {mode} | {big/r[3]:.1f} | {big/r[4]:.1f} |")
    (OUT / "zad1_czasy.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # wykres
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=False)
        for ax, impl in zip(axes, ["biblioteka", "własna"]):
            names = [k[1] for k in keys if k[0] == impl]
            x = range(len(names))
            w = 0.8 / (2 * len(sizes_mb))
            for j, mb in enumerate(sizes_mb):
                enc = [next(r[3] for r in rows if r[:3] == (impl, n, mb)) * 1000 for n in names]
                dec = [next(r[4] for r in rows if r[:3] == (impl, n, mb)) * 1000 for n in names]
                ax.bar([i + (2 * j) * w for i in x], enc, w, label=f"{mb} MB szyfr.")
                ax.bar([i + (2 * j + 1) * w for i in x], dec, w, label=f"{mb} MB deszyfr.", alpha=0.6)
            ax.set_xticks([i + 0.4 - w / 2 for i in x], names)
            ax.set_yscale("log")
            ax.set_ylabel("czas [ms] (skala log.)")
            ax.set_title(f"AES-128 – implementacja: {impl}")
            ax.grid(axis="y", alpha=0.3)
            ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(OUT / "zad1_czasy.png", dpi=120)
    except ImportError:
        pass
    print(f"\nZapisano wyniki w katalogu {OUT}")


if __name__ == "__main__":
    main()
