"""Zadanie 9: zbiera p-wartości z wyników pakietu NIST STS (wyniki/nist_sts/) w jedną tabelę.

Najpierw trzeba uruchomić pakiet:  bash uruchom_nist_sts.sh <katalog_sts>   (w WSL / Linuksie)
Użycie:                            python nist_podsumowanie.py
Wynik:                             wyniki/nist_sts/podsumowanie.md
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STS_DIR = os.path.join(HERE, "wyniki", "nist_sts")
ALPHA = 0.01

# katalog pakietu -> (nazwa w tabeli, opis wielu p-wartości)
TESTS = [
    ("Frequency", "Frequency (Monobit)", None),
    ("BlockFrequency", "Block Frequency (M = 128)", None),
    ("CumulativeSums", "Cumulative Sums", "forward / reverse"),
    ("Runs", "Runs", None),
    ("LongestRun", "Longest Run of Ones", None),
    ("Rank", "Binary Matrix Rank", None),
    ("FFT", "Discrete Fourier Transform", None),
    ("NonOverlappingTemplate", "Non-overlapping Template (m = 9)", "szablonów"),
    ("OverlappingTemplate", "Overlapping Template (m = 9)", None),
    ("Universal", "Maurer's Universal", None),
    ("ApproximateEntropy", "Approximate Entropy (m = 10)", None),
    ("RandomExcursions", "Random Excursions", "stanów"),
    ("RandomExcursionsVariant", "Random Excursions Variant", "stanów"),
    ("LinearComplexity", "Linear Complexity (M = 500)", None),
    ("Serial", "Serial (m = 16)", "p1 / p2"),
]


def read_p_values(test_dir):
    with open(os.path.join(STS_DIR, test_dir, "results.txt")) as f:
        return [float(line) for line in f if line.strip()]


def min_proportion(k):
    """Minimalny odsetek zaliczeń wg SP 800-22, rozdz. 4.2.1."""
    return (1 - ALPHA) - 3 * math.sqrt(ALPHA * (1 - ALPHA) / k)


def excursion_cycles(test_dir):
    with open(os.path.join(STS_DIR, test_dir, "stats.txt")) as f:
        text = f.read()
    cycles = int(re.search(r"Number Of Cycles \(J\) = (\d+)", text).group(1))
    return cycles, "NOT APPLICABLE" not in text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lines = ["# NIST STS 2.1.2 – podsumowanie", "",
             "| Test | p-wartość | Wynik (α = 0,01) | Uwagi |", "|---|---:|:---:|---|"]
    passed_tests = applicable_tests = 0

    for test_dir, name, multi in TESTS:
        p = read_p_values(test_dir)
        note = ""
        if test_dir.startswith("RandomExcursions"):
            cycles, applicable = excursion_cycles(test_dir)
            if not applicable:
                lines.append(f"| {name} | – | nie dotyczy | J = {cycles} cykli < 500 – test niewykonalny "
                             f"dla tego ciągu (SP 800-22, 2.14.7) |")
                continue
            note = f"J = {cycles} cykli; "
        applicable_tests += 1

        if multi in ("szablonów", "stanów"):
            good = sum(x >= ALPHA for x in p)
            ok = good / len(p) >= min_proportion(len(p))
            value = f"min {min(p):.6f}"
            note += f"{good}/{len(p)} {multi} z p ≥ 0,01 (wymagane ≥ {100 * min_proportion(len(p)):.2f} %)".replace(".", ",")
        elif multi:
            ok = min(p) >= ALPHA
            value = " / ".join(f"{x:.6f}" for x in p)
            note += multi
        else:
            ok = p[0] >= ALPHA
            value = f"{p[0]:.6f}"
        passed_tests += ok
        lines.append(f"| {name} | {value} | {'TAK' if ok else 'NIE'} | {note.rstrip('; ')} |")

    lines += ["", f"**Zaliczone: {passed_tests} / {applicable_tests} wykonalnych testów.**", ""]
    out = os.path.join(STS_DIR, "podsumowanie.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
