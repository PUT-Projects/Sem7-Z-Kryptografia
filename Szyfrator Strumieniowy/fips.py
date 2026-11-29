"""Zadanie 2: cztery testy statystyczne FIPS 140-2 dla ciągu 20 000 bitów.

Testy: pojedynczych bitów (monobit), serii, długiej serii, pokerowy.
Każdy wynik zawiera obliczone statystyki i odpowiedź TAK/NIE (SPEŁNIONY/NIESPEŁNIONY).

Użycie:
    python fips.py ciag.txt                 # plik .txt ze znakami 0/1
    python fips.py ciag.bin                 # plik binarny (8 bitów na bajt)
    python fips.py ciag.bin --start 0       # dłuższy ciąg: podciąg od pozycji 0, bez pytania
    python fips.py ciag.bin --md raport.md  # dodatkowo zapisz raport w Markdown
    python fips.py --bbs 512                # wygeneruj 20 000 bitów BBS (moduł 512 b) i przetestuj
    python fips.py                          # zapyta o ścieżkę pliku

Ciąg krótszy niż 20 000 bitów jest odrzucany; dla dłuższego program pyta, czy obciąć go
do pierwszych 20 000 bitów, czy wybrać podciąg od podanej pozycji.
"""
import sys
from itertools import groupby

from bbs import generate_bbs_sequence, generate_blum_a_pair, load_bits

FIPS_LENGTH = 20000

# Przedziały akceptacji FIPS 140-2 (granice włącznie)
MONOBIT_RANGE = (9726, 10274)            # 9725 < n1 < 10275
POKER_RANGE = (2.16, 46.17)              # 2.16 < X < 46.17 (granice wyłącznie)
RUN_RANGES = {                           # długość serii -> (min, max), tak samo dla 0 i 1
    1: (2315, 2685),
    2: (1114, 1386),
    3: (527, 723),
    4: (240, 384),
    5: (103, 209),
    6: (103, 209),                       # 6 oznacza "6 i więcej"
}
LONG_RUN_LIMIT = 26                      # seria długości >= 26 oznacza niespełnienie testu


# --------------------------------------------------------------------------- #
# Testy
# --------------------------------------------------------------------------- #
def single_bit_test(bits):
    ones = sum(bits)
    lo, hi = MONOBIT_RANGE
    return {"test": "Single-bit test", "ones": ones, "zeros": len(bits) - ones,
            "range": f"{lo} <= ones <= {hi}", "passed": lo <= ones <= hi}


def run_lengths(bits):
    """Lista (bit, długość serii) dla kolejnych serii w ciągu."""
    return [(bit, len(list(group))) for bit, group in groupby(bits)]


def run_test(bits):
    counts = {bit: {length: 0 for length in RUN_RANGES} for bit in (0, 1)}
    for bit, length in run_lengths(bits):
        counts[bit][min(length, 6)] += 1

    details = []
    for bit in (0, 1):
        for length, (lo, hi) in RUN_RANGES.items():
            count = counts[bit][length]
            details.append({"bit": bit, "length": f"{length}{'+' if length == 6 else ''}",
                            "count": count, "range": f"{lo}–{hi}", "passed": lo <= count <= hi})
    return {"test": "Run test", "details": details, "passed": all(d["passed"] for d in details)}


def long_run_test(bits):
    longest = max(length for _, length in run_lengths(bits))
    return {"test": "Long-run test", "longest_run": longest,
            "range": f"longest run < {LONG_RUN_LIMIT}", "passed": longest < LONG_RUN_LIMIT}


def poker_test(bits, m=4):
    k = len(bits) // m                                    # 5000 segmentów 4-bitowych
    counts = [0] * (2 ** m)
    for i in range(k):
        value = 0
        for bit in bits[i * m:(i + 1) * m]:
            value = (value << 1) | bit
        counts[value] += 1
    x = (2 ** m) / k * sum(c * c for c in counts) - k
    lo, hi = POKER_RANGE
    return {"test": "Poker test", "X": round(x, 4), "counts": counts,
            "range": f"{lo} < X < {hi}", "passed": lo < x < hi}


def run_all_tests(bits):
    return [single_bit_test(bits), run_test(bits), long_run_test(bits), poker_test(bits)]


# --------------------------------------------------------------------------- #
# Raport
# --------------------------------------------------------------------------- #
def verdict(ok):
    return "TAK (SPEŁNIONY)" if ok else "NIE (NIESPEŁNIONY)"


def print_report(results):
    print("\n" + "=" * 60)
    print("FIPS 140-2 test results")
    print("=" * 60)
    for r in results:
        print(f"\n{r['test']}")
        if r["test"] == "Single-bit test":
            print(f"  ones = {r['ones']}, zeros = {r['zeros']}  (required: {r['range']})")
        elif r["test"] == "Run test":
            print(f"  {'bit':<4}{'length':<8}{'count':<8}{'range':<12}ok")
            for d in r["details"]:
                print(f"  {d['bit']:<4}{d['length']:<8}{d['count']:<8}{d['range']:<12}"
                      f"{'TAK' if d['passed'] else 'NIE'}")
        elif r["test"] == "Long-run test":
            print(f"  longest run = {r['longest_run']}  (required: {r['range']})")
        elif r["test"] == "Poker test":
            print(f"  X = {r['X']}  (required: {r['range']})")
            print(f"  f(i) = {r['counts']}")
        print(f"  Result: {verdict(r['passed'])}")
    print("\n" + "-" * 60)
    print(f"OVERALL: {verdict(all(r['passed'] for r in results))}")
    print("-" * 60)


def markdown_report(results, title, note=""):
    single, runs, long_run, poker = results
    lines = [f"### {title}", ""]
    if note:
        lines += [f"> {note}", ""]
    lines += [
        "| Test | Statystyka | Wymaganie | Wynik |",
        "|---|---|---|---|",
        f"| pojedynczych bitów | jedynek = {single['ones']}, zer = {single['zeros']} "
        f"| 9726 ≤ jedynek ≤ 10274 | {verdict(single['passed'])} |",
        f"| serii | tabela poniżej | wszystkie liczności w przedziałach | {verdict(runs['passed'])} |",
        f"| długiej serii | najdłuższa seria = {long_run['longest_run']} "
        f"| < {LONG_RUN_LIMIT} | {verdict(long_run['passed'])} |",
        f"| pokerowy | X = {poker['X']} | 2,16 < X < 46,17 | {verdict(poker['passed'])} |",
        "",
        "Test serii – liczba serii danej długości:",
        "",
        "| długość | zera | jedynki | przedział | OK |",
        "|---|---:|---:|---|:---:|",
    ]
    zeros = runs["details"][:6]
    ones = runs["details"][6:]
    for z, o in zip(zeros, ones):
        lines.append(f"| {z['length']} | {z['count']} | {o['count']} | {z['range']} "
                     f"| {'TAK' if z['passed'] and o['passed'] else 'NIE'} |")
    lines += ["", f"Test pokerowy – f(i) = {poker['counts']}", "",
              f"**Wynik łączny: {verdict(all(r['passed'] for r in results))}**", ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Przygotowanie ciągu
# --------------------------------------------------------------------------- #
def ask_int(prompt, lo, hi):
    while True:
        try:
            value = int(input(prompt))
            if lo <= value <= hi:
                return value
        except ValueError:
            pass
        print(f"Please enter an integer between {lo} and {hi}.")


def prepare_sequence(bits, start=None):
    """Zwraca dokładnie FIPS_LENGTH bitów albo None, jeśli ciągu nie da się użyć.

    start=None - dla dłuższego ciągu program pyta użytkownika, co zrobić.
    """
    n = len(bits)
    if n < FIPS_LENGTH:
        print(f"Sequence too short: {n} bits, {FIPS_LENGTH} required "
              f"({FIPS_LENGTH - n} missing). Cannot be tested.")
        return None
    if n == FIPS_LENGTH:
        return bits

    last = n - FIPS_LENGTH
    if start is None:
        print(f"Sequence is {n} bits long; {FIPS_LENGTH} required.")
        print(f"  1) Truncate (use the first {FIPS_LENGTH} bits)")
        print("  2) Choose a substring (start position)")
        print("  3) Skip this sequence")
        choice = ask_int("Select option [1-3]: ", 1, 3)
        if choice == 3:
            return None
        start = 0 if choice == 1 else ask_int(f"Start position (0-{last}): ", 0, last)
    if not 0 <= start <= last:
        print(f"Start position must be between 0 and {last}.")
        return None
    return bits[start:start + FIPS_LENGTH]


def check_sequence(bits, label="", start=None, md_path=None):
    if label:
        print(f"\n### {label}")
    prepared = prepare_sequence(bits, start)
    if prepared is None:
        return None
    results = run_all_tests(prepared)
    print_report(results)
    if md_path:
        note = "" if len(bits) == FIPS_LENGTH else \
            f"Ciąg ma {len(bits)} bitów – testowano bity od pozycji {start or 0} (20 000 bitów)."
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(markdown_report(results, label, note))
        print(f"Markdown report saved to {md_path}")
    return results


# --------------------------------------------------------------------------- #
# Program
# --------------------------------------------------------------------------- #
def pop_option(argv, name):
    """Usuwa z argv opcję `name WARTOŚĆ` i zwraca wartość (albo None)."""
    if name not in argv:
        return argv, None
    i = argv.index(name)
    if i + 1 >= len(argv):
        raise ValueError(f"missing value after {name}")
    return argv[:i] + argv[i + 2:], argv[i + 1]


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        argv, md_path = pop_option(argv, "--md")
        argv, start = pop_option(argv, "--start")
        start = None if start is None else int(start)
        argv, bbs_bits = pop_option(argv, "--bbs")
    except ValueError as e:
        print(f"Error: {e}\n{__doc__}")
        return

    if bbs_bits is not None:
        blum, a = generate_blum_a_pair(int(bbs_bits))
        bits = generate_bbs_sequence(blum, a, FIPS_LENGTH)
        check_sequence(bits, f"BBS (n = {blum}, a = {a})", md_path=md_path)
        return

    path = argv[1] if len(argv) > 1 else input("Path to .txt (0/1) or binary file: ").strip()
    try:
        bits = load_bits(path)
    except (OSError, ValueError) as e:
        print(f"Could not read '{path}': {e}")
        return
    if not bits:
        print("File contains no bits.")
        return
    check_sequence(bits, f"`{path}`", start=start, md_path=md_path)


if __name__ == "__main__":
    main(sys.argv)
