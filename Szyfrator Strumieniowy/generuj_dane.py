"""Zadania 4 i 8: generuje wszystkie ciągi BBS do dane/ciagi_bbs/.

Każdy ciąg ma własną, poprawną liczbę Bluma (p, q pierwsze, ≡ 3 mod 4). Ziarna generatora
liczb losowych są stałe, więc uruchomienie skryptu ponownie daje dokładnie te same pliki.
Parametry (n, a oraz czynniki p, q - w praktyce tajne) trafiają do dane/ciagi_bbs/parametry.md.

Użycie:  python generuj_dane.py
"""
import os
import random
import time

from bbs import generate_bbs_sequence, generate_blum_parameters, is_probable_prime, save_bits

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "dane", "ciagi_bbs")

# nazwa pliku -> (długość modułu n w bitach, długość ciągu w bitach)
SEQUENCES = {
    "bbs512_20k.bin": (512, 20_000),
    "bbs1024_20k.bin": (1024, 20_000),
    "bbs2048_20k.bin": (2048, 20_000),
    "bbs4096_50k.bin": (4096, 50_000),
    "bbs2048_1M.bin": (2048, 1_000_000),
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    lines = ["# Parametry ciągów BBS", "",
             "Wygenerowane przez `generuj_dane.py` (ziarno generatora liczb losowych = nazwa pliku).",
             "Dla każdego ciągu: n = p·q, p i q pierwsze (test Millera-Rabina, 40 rund), "
             "p ≡ q ≡ 3 (mod 4), NWD(a, n) = 1.",
             "Czynniki p i q są podane tylko po to, żeby można było sprawdzić poprawność liczby Bluma –",
             "w prawdziwym zastosowaniu są tajne.", ""]

    for name, (size, length) in SEQUENCES.items():
        start = time.time()
        rng = random.Random(name)
        n, a, p, q = generate_blum_parameters(size, rng)
        assert is_probable_prime(p) and is_probable_prime(q) and p % 4 == 3 and q % 4 == 3

        bits = generate_bbs_sequence(n, a, length)
        save_bits(bits, os.path.join(OUT_DIR, name))
        print(f"{name}: n = {n.bit_length()} b, {length} bits, ones = {sum(bits)} "
              f"({time.time() - start:.1f} s)")

        lines += [f"## {name}", "",
                  f"- długość ciągu: {length} bitów, moduł n: {n.bit_length()} bitów",
                  f"- `n = {n}`", f"- `a = {a}`", f"- `p = {p}`", f"- `q = {q}`", ""]

    with open(os.path.join(OUT_DIR, "parametry.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Parameters saved to {os.path.join(OUT_DIR, 'parametry.md')}")


if __name__ == "__main__":
    main()
