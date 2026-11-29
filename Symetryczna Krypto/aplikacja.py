"""
Interaktywna aplikacja: szyfrowanie / deszyfrowanie AES w trybach ECB, CBC, CTR
(tryby zaimplementowane samodzielnie na bazie AES-ECB – patrz tryby.py).

Wszystkie parametry (tryb, klucz, IV/nonce, dopełnienie) ustala użytkownik; program
podpowiada wartości domyślne (Enter = akceptacja sugestii).
Po zaszyfrowaniu można wykonać modyfikacje szyfrogramu z zadania 7 i porównać wynik
deszyfrowania z wiadomością pierwotną.

Uruchomienie:  python aplikacja.py
"""
from __future__ import annotations

import base64
import os
import sys

import modyfikacje as M
import tryby
from tryby import BLOCK, blocks

if os.name == "nt":
    os.system("")  # włącza obsługę kolorów ANSI w konsoli Windows
try:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")
except Exception:
    pass

COL = ["\033[30;46m", "\033[30;43m"]
RED, GRN, BOLD, RST = "\033[41;97m", "\033[32m", "\033[1m", "\033[0m"


def ask(prompt: str, default: str) -> str:
    v = input(f"{prompt} [{default}]: ").strip()
    return v or default


def ask_hex(prompt: str, default: bytes, length: tuple[int, ...]) -> bytes:
    while True:
        v = ask(prompt + " (HEX)", default.hex())
        try:
            b = bytes.fromhex(v)
            if len(b) in length:
                return b
            print(f"  ! wymagana długość: {' / '.join(str(x) for x in length)} B")
        except ValueError:
            print("  ! niepoprawny zapis szesnastkowy")


def show(label: str, data: bytes, ref: bytes | None = None, bits: bool = False):
    print(f"{BOLD}{label}{RST} ({len(data)} B, {len(data) / BLOCK:.2f} bloku)")
    for i, b in enumerate(blocks(data)):
        hx = []
        for k, x in enumerate(b):
            p = i * BLOCK + k
            bad = ref is not None and (p >= len(ref) or ref[p] != x)
            hx.append(f"{RED}{x:02x}{COL[i % 2]}" if bad else f"{x:02x}")
        txt = "".join(chr(x) if 32 <= x < 127 else "·" for x in b)
        line = f"  {COL[i % 2]} #{i:<2} {' '.join(hx):<47} {RST} |{txt}|"
        if bits:
            line += "  " + " ".join(f"{x:08b}" for x in b)
        print(line)


def read_message() -> bytes:
    print("Źródło wiadomości: 1) tekst (UTF-8)  2) HEX  3) plik  4) przykład")
    c = ask("Wybór", "1")
    if c == "2":
        return bytes.fromhex(input("HEX: "))
    if c == "3":
        with open(input("Ścieżka pliku: ").strip('" '), "rb") as f:
            return f.read()
    if c == "4":
        return b"Badanie jakosci szyfrow blokowych: AES-128 w trybach ECB, CBC oraz CTR. Test 123"
    return input("Tekst: ").encode("utf-8")


def configure():
    names = list(tryby.MODES)
    print("\nTryby: " + ", ".join(f"{i + 1}) {n}" for i, n in enumerate(names)))
    mname = names[int(ask("Tryb", "2")) - 1]
    key = ask_hex("Klucz AES 128/192/256 bit – sugestia losowa", os.urandom(16), (16, 24, 32))
    iv = None
    if mname != "ECB":
        what = "Nonce/licznik początkowy" if mname == "CTR" else "Wektor IV"
        iv = ask_hex(f"{what} 128 bit – sugestia losowa", os.urandom(16), (16,))
    padding = "NONE"
    if tryby.MODES[mname].needs_padding:
        print("Dopełnienie: " + ", ".join(tryby.PADDINGS))
        padding = ask("Metoda dopełnienia", "PKCS7").upper()
    else:
        print(f"{mname} działa jak szyfr strumieniowy – dopełnienie nie jest potrzebne.")
    return tryby.MODES[mname](key, iv, padding)


def main():
    print(f"{BOLD}AES – tryby pracy szyfru blokowego{RST}")
    print("Alfabet wejściowy/wyjściowy: bajty 0x00–0xFF (tekst kodowany UTF-8).")
    mode = configure()
    while True:
        print(f"\n{BOLD}Menu{RST} [{mode.name}]: 1) szyfruj  2) deszyfruj (HEX)  3) zmień parametry  0) koniec")
        c = ask("Wybór", "1")
        if c == "0":
            break
        if c == "3":
            mode = configure()
            continue
        try:
            if c == "2":
                ct = bytes.fromhex(input("Szyfrogram HEX: "))
                pt = mode.decrypt(ct)
                show("Odszyfrowano", pt, bits=True)
                print("Tekst:", pt.decode("utf-8", errors="replace"))
                continue
            pt = read_message()
            show("Wiadomość jawna", pt, bits=True)
            ct = mode.encrypt(pt)
            show("Szyfrogram", ct, bits=True)
            print("Base64:", base64.b64encode(ct).decode())
            dec = mode.decrypt(ct)
            print("Weryfikacja deszyfrowania:", f"{GRN}POPRAWNE{RST}" if dec == pt else f"{RED}BŁĄD{RST}")
            ref = mode.decrypt_raw(ct)
            while True:
                mods = M.modyfikacje(ct, 1)
                print("\nModyfikacje szyfrogramu: " + "  ".join(f"{k}) {d}" for k, d, _ in mods) + "  0) powrót")
                k = ask("Wybór", "0")
                if k == "0":
                    break
                sel = [m for m in mods if m[0] == k]
                if not sel:
                    continue
                _, desc, mct = sel[0]
                if len(blocks(ct)) > 2:
                    blk = int(ask(f"Numer modyfikowanego bloku (0–{len(blocks(ct)) - 2})", "1"))
                    sel = [m for m in M.modyfikacje(ct, blk) if m[0] == k]
                    _, desc, mct = sel[0]
                print(f"\n{BOLD}{desc}{RST}")
                show("Zmodyfikowany szyfrogram", mct, ref=ct if len(mct) == len(ct) else None)
                raw, note = M.odszyfruj_bezpiecznie(mode, mct)
                if note:
                    print("  " + note)
                show("Wynik deszyfrowania (czerwone = różnica względem oryginału)", raw, ref=ref)
                for i, a in enumerate(M.analiza_blokow(ref, raw)):
                    print(f"   P'{i}: {a['opis']}")
                print("  Podsumowanie:", M.podsumuj(M.analiza_blokow(ref, raw), ref, raw))
        except Exception as e:  # noqa: BLE001
            print(f"{RED} Błąd: {e} {RST}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
