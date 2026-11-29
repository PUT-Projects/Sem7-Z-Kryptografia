"""Generator ciągów binarnych BBS (Blum-Blum-Shub) i wspólne funkcje do plików z bitami.

Zadanie 1: zaimplementować generator ciągów binarnych BBS (w celu uzyskania długich
okresów wykorzystać biblioteki obsługujące duże liczby - w Pythonie typ `int`).

Algorytm (GeneratorBBS.pdf):
    wejście:  liczba Bluma n = p*q (p, q pierwsze, p ≡ q ≡ 3 mod 4),
              długość ciągu r, ziarno a, NWD(a, n) = 1
    x0 = a^2 mod n
    dla i = 1..r:  x_i = x_{i-1}^2 mod n,  b_i = najmłodszy bit x_i

Użycie:
    python bbs.py BITS LENGTH          # losowa liczba Bluma o BITS bitach, ciąg LENGTH bitów
    python bbs.py N A LENGTH           # podane n, a i długość ciągu
    python bbs.py ... -o plik.bin      # zapis do pliku (.bin - binarnie, .txt - znaki 0/1)
"""
import random
import sys
from math import gcd

# --------------------------------------------------------------------------- #
# Liczby Bluma
# --------------------------------------------------------------------------- #
SMALL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47,
                53, 59, 61, 67, 71, 73, 79, 83, 89, 97)


def is_probable_prime(n: int, rounds: int = 40, rng=None) -> bool:
    """Test Millera-Rabina; prawdopodobieństwo pomyłki < 4^-rounds."""
    rng = rng or random.SystemRandom()
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n % p == 0:
            return n == p

    # n - 1 = d * 2^s, d nieparzyste
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1

    for _ in range(rounds):
        x = pow(rng.randrange(2, n - 1), d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False            # znaleziono świadka złożoności
    return True


def generate_blum_prime(bits: int, rng=None) -> int:
    """Losowa liczba pierwsza p o dokładnie `bits` bitach, p ≡ 3 (mod 4)."""
    rng = rng or random.SystemRandom()
    while True:
        # dwa najstarsze bity = 1 (iloczyn dwóch takich liczb ma pełną długość), p ≡ 3 (mod 4)
        p = rng.getrandbits(bits) | (0b11 << (bits - 2)) | 0b11
        if is_probable_prime(p, rng=rng):
            return p


def generate_blum_a_pair(size: int, rng=None) -> tuple[int, int]:
    """Losowa liczba Bluma n o `size` bitach i ziarno a względnie pierwsze z n.

    Domyślnie liczby losuje random.SystemRandom() (entropia systemu operacyjnego);
    dla powtarzalnych wyników można podać rng=random.Random(ziarno).
    """
    n, a, _, _ = generate_blum_parameters(size, rng)
    return n, a


def generate_blum_parameters(size: int, rng=None) -> tuple[int, int, int, int]:
    """Jak generate_blum_a_pair, ale zwraca też czynniki: (n, a, p, q)."""
    rng = rng or random.SystemRandom()
    p = generate_blum_prime(size // 2, rng)
    q = generate_blum_prime(size - size // 2, rng)
    while q == p:
        q = generate_blum_prime(size - size // 2, rng)
    n = p * q

    a = rng.randint(2, n - 1)
    while gcd(a, n) != 1:
        a = rng.randint(2, n - 1)
    return n, a, p, q


# --------------------------------------------------------------------------- #
# Generator BBS
# --------------------------------------------------------------------------- #
def generate_bbs_sequence(blum: int, a: int, length: int) -> list[int]:
    """Ciąg `length` bitów BBS dla liczby Bluma `blum` i ziarna `a`."""
    x = a * a % blum                      # x0
    sequence = []
    for _ in range(length):
        x = x * x % blum                  # x_i = x_{i-1}^2 mod n
        sequence.append(x & 1)            # b_i = najmłodszy bit x_i
    return sequence


# --------------------------------------------------------------------------- #
# Pliki z bitami
#   .txt - znaki '0' i '1' (białe znaki i nowe linie są pomijane)
#   inne - plik binarny, 8 bitów na bajt, od najstarszego bitu
# --------------------------------------------------------------------------- #
def bytes_to_bits(data: bytes) -> list[int]:
    return [(byte >> i) & 1 for byte in data for i in range(7, -1, -1)]


def bits_to_bytes(bits: list[int]) -> bytes:
    """Bity -> bajty; niepełny ostatni bajt jest dopełniany zerami z prawej."""
    padded = list(bits) + [0] * (-len(bits) % 8)
    return bytes(int("".join(map(str, padded[i:i + 8])), 2) for i in range(0, len(padded), 8))


def load_binary_sequences(file_path: str) -> list[int]:
    """Plik .txt z ciągiem znaków 0/1."""
    with open(file_path, "r", encoding="ascii", errors="replace") as f:
        text = f.read()
    bits = [int(c) for c in text if c in "01"]
    if len(bits) != sum(not c.isspace() for c in text):
        raise ValueError(f"'{file_path}' contains characters other than 0, 1 and whitespace")
    return bits


def load_raw_binary_file(file_path: str) -> list[int]:
    """Plik binarny -> lista bitów."""
    with open(file_path, "rb") as f:
        return bytes_to_bits(f.read())


def load_bits(file_path: str) -> list[int]:
    """Wczytuje ciąg bitów: .txt jako znaki 0/1, każdy inny plik binarnie."""
    if file_path.lower().endswith(".txt"):
        return load_binary_sequences(file_path)
    return load_raw_binary_file(file_path)


def save_bits(bits: list[int], file_path: str) -> None:
    """Zapisuje ciąg bitów: .txt jako znaki 0/1, każdy inny plik binarnie."""
    if file_path.lower().endswith(".txt"):
        with open(file_path, "w", encoding="ascii") as f:
            f.write("".join(map(str, bits)))
    else:
        with open(file_path, "wb") as f:
            f.write(bits_to_bytes(bits))


# --------------------------------------------------------------------------- #
# Program
# --------------------------------------------------------------------------- #
USAGE = """Usage:
  python bbs.py BITS LENGTH [-o FILE]     random Blum number of BITS bits
  python bbs.py N A LENGTH [-o FILE]      given Blum number N and seed A
Examples:
  python bbs.py 512 20000 -o dane/ciagi_bbs/test.bin
  python bbs.py 713 239 20"""


def main(argv: list[str]) -> None:
    output = None
    if "-o" in argv:
        i = argv.index("-o")
        output = argv[i + 1] if i + 1 < len(argv) else None
        argv = argv[:i] + argv[i + 2:]
        if output is None:
            print(USAGE)
            return

    try:
        numbers = [int(x) for x in argv[1:]]
    except ValueError:
        print(USAGE)
        return

    if len(numbers) == 2:
        bits, length = numbers
        blum, a = generate_blum_a_pair(bits)
    elif len(numbers) == 3:
        blum, a, length = numbers
        if gcd(a, blum) != 1:
            print("Error: gcd(a, n) must be 1.")
            return
    else:
        print(USAGE)
        return

    sequence = generate_bbs_sequence(blum, a, length)
    print(f"n = {blum}\na = {a}")
    if output:
        save_bits(sequence, output)
        print(f"{length} bits saved to {output}")
    else:
        print("".join(map(str, sequence)))


if __name__ == "__main__":
    main(sys.argv)
