"""Zadania 5 i 7: testy FIPS 140-2 dla ciągów z dane/ciagi_bbs/ oraz szyfrowanie wiadomości.

Wyniki:
    wyniki/fips/<ciąg>.md           pełny raport FIPS dla każdego ciągu (pierwsze 20 000 bitów)
    wyniki/fips/podsumowanie.md     tabela zbiorcza
    wyniki/szyfrogramy/             szyfrogram, odszyfrowana wiadomość, raporty FIPS
                                    wiadomości jawnej i szyfrogramu

Najpierw trzeba wygenerować dane:  python generuj_dane.py
Użycie:                            python przelicz_wyniki.py
"""
import os
import sys

from bbs import load_bits
from fips import FIPS_LENGTH, markdown_report, run_all_tests, verdict
from generuj_dane import OUT_DIR as SEQ_DIR, SEQUENCES
from stream_cipher import load_message_as_bits, save_encoded_message, stream_encode

HERE = os.path.dirname(os.path.abspath(__file__))
MSG_DIR = os.path.join(HERE, "dane", "wiadomosci")
FIPS_DIR = os.path.join(HERE, "wyniki", "fips")
CIPHER_DIR = os.path.join(HERE, "wyniki", "szyfrogramy")

MESSAGE = "message2.txt"            # wiadomość z punktu 7 (5439 B = 43 512 bitów)
KEY = "bbs4096_50k.bin"             # klucz z punktu 4 (50 000 bitów)


def fips_report(bits, title, path):
    results = run_all_tests(bits[:FIPS_LENGTH])
    note = "" if len(bits) == FIPS_LENGTH else \
        f"Ciąg ma {len(bits)} bitów – testowano pierwsze {FIPS_LENGTH} bitów."
    with open(path, "w", encoding="utf-8") as f:
        f.write(markdown_report(results, title, note))
    return results


def summary_row(name, results):
    single, runs, long_run, poker = results
    return (f"| `{name}` | {single['ones']} | {'TAK' if runs['passed'] else 'NIE'} "
            f"| {long_run['longest_run']} | {poker['X']} | {verdict(all(r['passed'] for r in results))} |")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(FIPS_DIR, exist_ok=True)
    os.makedirs(CIPHER_DIR, exist_ok=True)

    header = ["| Ciąg | jedynek | serie | najdłuższa seria | X (poker) | Wynik |",
              "|---|---:|:---:|---:|---:|---|"]

    # --- punkt 5: FIPS dla wygenerowanych ciągów
    rows = []
    for name in SEQUENCES:
        bits = load_bits(os.path.join(SEQ_DIR, name))
        results = fips_report(bits, f"`{name}`", os.path.join(FIPS_DIR, name.replace(".bin", ".md")))
        rows.append(summary_row(name, results))

    # --- punkt 7: szyfrowanie, deszyfrowanie, FIPS wiadomości i szyfrogramu
    key = load_bits(os.path.join(SEQ_DIR, KEY))
    plain = load_message_as_bits(os.path.join(MSG_DIR, MESSAGE))
    cipher = stream_encode(plain, key)
    cipher_path = os.path.join(CIPHER_DIR, "szyfrogram_" + MESSAGE.replace(".txt", ".bin"))
    save_encoded_message(cipher, cipher_path)

    decrypted = stream_encode(load_message_as_bits(cipher_path), key)
    decrypted_path = os.path.join(CIPHER_DIR, "odszyfrowane_" + MESSAGE)
    save_encoded_message(decrypted, decrypted_path)
    with open(decrypted_path, "rb") as f1, open(os.path.join(MSG_DIR, MESSAGE), "rb") as f2:
        same = f1.read() == f2.read()

    plain_res = fips_report(plain, f"wiadomość jawna `{MESSAGE}`",
                            os.path.join(CIPHER_DIR, "fips_wiadomosc_jawna.md"))
    cipher_res = fips_report(cipher, f"szyfrogram `{os.path.basename(cipher_path)}`",
                             os.path.join(CIPHER_DIR, "fips_szyfrogram.md"))

    lines = ["# FIPS 140-2 – podsumowanie", "",
             "Pierwsze 20 000 bitów każdego ciągu. Pełne raporty w plikach obok.", ""]
    lines += header + rows
    lines += ["", f"## Szyfrowanie (`{MESSAGE}`, klucz `{KEY}`)", "",
              f"- wiadomość: {len(plain)} bitów, klucz: {len(key)} bitów",
              f"- odszyfrowana wiadomość identyczna z oryginałem: {'TAK' if same else 'NIE'}", ""]
    lines += header + [summary_row(f"{MESSAGE} (jawna)", plain_res),
                       summary_row(os.path.basename(cipher_path), cipher_res)]
    summary = "\n".join(lines) + "\n"
    with open(os.path.join(FIPS_DIR, "podsumowanie.md"), "w", encoding="utf-8") as f:
        f.write(summary)
    print(summary)


if __name__ == "__main__":
    main()
