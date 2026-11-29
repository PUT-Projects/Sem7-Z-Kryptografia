"""
StegoLab – aplikacja do ukrywania wiadomości w plikach graficznych BMP (LSB i patchwork).

Tryb interaktywny (menu):   python aplikacja.py
Tryb wiersza poleceń:       python aplikacja.py --help
    python aplikacja.py info
    python aplikacja.py pojemnosc obraz.bmp [--bity 0,1] [--kanaly RGB]
    python aplikacja.py ukryj nosnik.bmp wynik.bmp --tekst "wiadomość" [opcje]
    python aplikacja.py ukryj nosnik.bmp wynik.bmp --plik dane.bin [opcje]
    python aplikacja.py odczytaj wynik.bmp [--haslo H] [--zapisz plik]
    python aplikacja.py pw-oznacz nosnik.bmp wynik.bmp --klucz K [--id TEKST] [--delta 3]
    python aplikacja.py pw-wykryj obraz.bmp --klucz K [--dl-id N]
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

import stego as S

APP_NAME = "StegoLab"
APP_VERSION = "1.0"
AUTHOR = "Mateusz Chlebosz"
COURSE = "Kryptografia – Steganografia, Politechnika Poznańska"

if os.name == "nt":
    os.system("")  # kolory ANSI w konsoli Windows
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

BOLD, GRN, RED, RST = "\033[1m", "\033[32m", "\033[31m", "\033[0m"

INFO = f"""{BOLD}{APP_NAME} {APP_VERSION}{RST} – ukrywanie informacji w plikach graficznych
Autor: {AUTHOR}    ({COURSE})
Środowisko: Python 3.13, biblioteki Pillow (obrazy), numpy (obliczenia),
            cryptography (AES-GCM). System: dowolny (testowano Windows 11).

{BOLD}Algorytm 1 – LSB (najmniej znaczący bit) z modyfikacjami{RST}
  Każda składowa koloru piksela to liczba 0..255 (8 bitów). Zmiana najmłodszego bitu
  zmienia jasność składowej najwyżej o 1 – zmiana niewidoczna dla oka. Program zapisuje
  kolejne bity wiadomości w wybranych bitach (domyślnie bit 0; można wybrać np. bity 0,1
  albo bit 2 – „modyfikacja różnych bitów”) wybranych kanałów R, G, B kolejnych pikseli.
  • kierunek zapisu: poziomy (wierszami, od lewego górnego rogu) lub pionowy (kolumnami),
  • kolejność: sekwencyjna lub pseudolosowa – permutacja pikseli z generatora PCG64,
    którego ziarno to SHA-256(hasło, sól); bez hasła nie wiadomo, gdzie są bity,
  • nagłówek (32 B) w bicie 0 pierwszych pikseli: znacznik „STEG” (istnienie wiadomości),
    parametry osadzania, długość (koniec wiadomości), sól i suma CRC32,
  • opcjonalne szyfrowanie AES-256-GCM, klucz z hasła przez PBKDF2-HMAC-SHA256 (200 000 it.),
  • kontrola pojemności – zbyt duża wiadomość jest odrzucana przed modyfikacją obrazu.
  Pojemność [B] ≈ (szer·wys·liczba_kanałów·liczba_bitów)/8 − nagłówek.

{BOLD}Algorytm 2 – Patchwork (znak wodny){RST}
  Na podstawie klucza wybiera się pseudolosowo n par pikseli (a_i, b_i); jasność a_i
  zwiększa się o δ, a b_i zmniejsza o δ. W obrazie bez znaku średnia S = śr(a_i − b_i) ≈ 0,
  w oznaczonym S ≈ 2δ. Detekcja: z = S/(σ/√n); z > 4 → znak obecny. Kolejne grupy par
  kodują bity identyfikatora (bit 0 → odwrotny znak δ). Patchwork przenosi mało danych,
  ale jest odporny na kompresję JPEG i szum, w przeciwieństwie do LSB.

{BOLD}Dane wejściowe / wyjściowe{RST}
  Nośnik: wyłącznie plik BMP – 24-bitowy (RGB) lub 8-bitowy w odcieniach szarości (L).
  Wynik (steganogram): wyłącznie plik BMP. Inne formaty (PNG, JPEG, GIF, TIFF…) oraz inne
  tryby BMP są odrzucane z komunikatem; BMP jest bezstratny, więc nie niszczy wiadomości LSB.
  Wiadomość: tekst z klawiatury (UTF-8, polskie znaki) lub dowolny plik binarny
  (rozmiar ograniczony pojemnością obrazu). Odczytana wiadomość jest wyświetlana na ekranie
  i/lub zapisywana do pliku na życzenie użytkownika.
"""

HELP = f"""{BOLD}Pomoc{RST}
  1. Sprawdź pojemność nośnika (opcja 3) – ile bajtów zmieści się przy danych ustawieniach.
  2. Ukryj wiadomość (opcja 4): podaj obraz-nośnik, plik wynikowy (*.bmp),
     treść (tekst z klawiatury lub plik) i parametry. Enter = wartość domyślna w [nawiasie].
  3. Przekaż odbiorcy plik wynikowy i (jeśli użyto) hasło. Parametry osadzania są zapisane
     w nagłówku, odbiorca podaje tylko hasło.
  4. Odczytaj wiadomość (opcja 5): podaj obraz; tekst zostanie wyświetlony, plik zapisany.
  5. Patchwork (opcje 6, 7): oznaczenie obrazu znakiem wodnym z kluczem i jego wykrycie.
  Uwagi: program przyjmuje i zapisuje tylko pliki BMP (obraz w innym formacie przekonwertuj
  wcześniej do BMP, np. w Paincie). Nie konwertuj steganogramu do JPEG ani go nie skaluj – LSB tego nie
  przetrwa (program wykryje to dzięki CRC32). Dla większej pojemności wybierz więcej bitów
  (np. 0,1,2), ale zwiększa to zniekształcenia (PSNR spada o ~6 dB na każdy dodatkowy bit).
"""


# --------------------------------------------------------------------------- #
#  Wspólne operacje
# --------------------------------------------------------------------------- #
def parse_planes(s: str) -> tuple[int, ...]:
    try:
        planes = tuple(sorted({int(x) for x in s.replace(" ", "").split(",") if x}))
    except ValueError:
        raise S.StegoError("Bity podaj jako liczby 0..7 oddzielone przecinkami, np. 0,1")
    if not planes:
        raise S.StegoError("Nie wybrano żadnego bitu.")
    return planes


def print_capacity(path: str, params: S.LsbParams) -> None:
    arr, mode = S.load_image(path)
    h, w = arr.shape[:2]
    print(f"Obraz: {w}×{h} px, tryb {mode}, rozmiar pliku {Path(path).stat().st_size} B")
    print(f"Parametry: {params.describe()}")
    print(f"Pojemność: {S.capacity_bits(arr, params)} bitów → maks. {BOLD}{S.capacity_bytes(arr, params)} B{RST} tekstu"
          f" ({S.capacity_bytes(arr, params) / 1024:.1f} KiB)")


def do_embed(src: str, dst: str, data: bytes, params: S.LsbParams, password: str,
             filename: str | None) -> None:
    arr, mode = S.load_image(src)
    cap = S.capacity_bytes(arr, params, filename)
    out = S.lsb_embed(arr, data, params, password, filename)
    S.save_image(out, mode, dst)
    # weryfikacja: ponowny odczyt zapisanego pliku
    check = S.lsb_extract(S.load_image(dst)[0], password)
    ok = check.data == data
    print(f"{GRN}Zapisano {dst}{RST}: ukryto {len(data)} B z {cap} B możliwych "
          f"({100 * len(data) / max(cap, 1):.1f}% pojemności), PSNR = {S.psnr(arr, out):.2f} dB")
    print("Weryfikacja odczytu: " + (f"{GRN}OK{RST}" if ok else f"{RED}BŁĄD{RST}"))


def do_extract(path: str, password: str) -> S.Extracted:
    arr, _ = S.load_image(path)
    return S.lsb_extract(arr, password)


def do_pw_embed(src: str, dst: str, key: str, ident: str, delta: int) -> None:
    arr, mode = S.load_image(src)
    out = S.patchwork_embed(arr, key, delta, ident.encode("utf-8"))
    S.save_image(out, mode, dst)
    r = S.patchwork_detect(out, key, len(ident.encode("utf-8")))
    print(f"{GRN}Zapisano {dst}{RST}: PSNR = {S.psnr(arr, out):.2f} dB, par na bit = {r.pairs_per_group}, "
          f"z = {r.z:.1f}; długość identyfikatora do detekcji: {len(ident.encode('utf-8'))} B")


def do_pw_detect(path: str, key: str, id_len: int) -> None:
    arr, _ = S.load_image(path)
    r = S.patchwork_detect(arr, key, id_len)
    verdict = f"{GRN}ZNAK WODNY OBECNY{RST}" if r.present else f"{RED}brak znaku wodnego{RST}"
    print(f"S = {r.mean_diff:.3f}, z = {r.z:.2f} (próg 4.0) → {verdict}")
    if id_len and r.present:
        print(f"Identyfikator: {r.data.decode('utf-8', errors='replace')!r}")


# --------------------------------------------------------------------------- #
#  Tryb interaktywny
# --------------------------------------------------------------------------- #
def ask(prompt: str, default: str = "") -> str:
    v = input(f"{prompt}" + (f" [{default}]" if default else "") + ": ").strip().strip('"')
    return v or default


def ask_yes(prompt: str, default: bool = False) -> bool:
    return ask(prompt + " (t/n)", "t" if default else "n").lower().startswith("t")


def ask_params() -> tuple[S.LsbParams, str]:
    planes = parse_planes(ask("Bity do modyfikacji (0 = LSB, np. 0,1)", "0"))
    chans = ask("Kanały (podzbiór RGB)", "RGB").upper()
    vertical = ask("Kierunek zapisu: p = poziomo, v = pionowo", "p").lower().startswith("v")
    random_order = ask_yes("Pseudolosowa kolejność pikseli (wymaga hasła)?")
    encrypt = ask_yes("Szyfrować wiadomość AES-256-GCM (wymaga hasła)?")
    password = ""
    if random_order or encrypt:
        password = getpass.getpass("Hasło: ")
    return S.LsbParams(planes, chans, vertical, random_order, encrypt), password


def menu() -> None:
    print(f"\n{BOLD}=== {APP_NAME} {APP_VERSION} – steganografia w obrazach (LSB, patchwork) ==={RST}")
    print(f"Autor: {AUTHOR}")
    while True:
        print(f"\n{BOLD}MENU{RST}  1 INFO (opis algorytmów)  2 Pomoc  3 Pojemność obrazu\n"
              "      4 Ukryj wiadomość (LSB)    5 Odczytaj wiadomość (LSB)\n"
              "      6 Patchwork: oznacz obraz  7 Patchwork: wykryj znak   0 Koniec")
        choice = input("> ").strip()
        try:
            if choice == "0":
                return
            elif choice == "1":
                print(INFO)
            elif choice == "2":
                print(HELP)
            elif choice == "3":
                path = ask("Plik obrazu (*.bmp)")
                planes = parse_planes(ask("Bity (np. 0 lub 0,1)", "0"))
                print_capacity(path, S.LsbParams(planes, ask("Kanały", "RGB").upper()))
            elif choice == "4":
                src = ask("Obraz-nośnik (*.bmp)")
                arr, _ = S.load_image(src)
                dst = ask("Plik wynikowy (*.bmp)", str(Path(src).with_name(Path(src).stem + "_stego.bmp")))
                params, password = ask_params()
                print(f"Pojemność przy tych parametrach: {S.capacity_bytes(arr, params)} B")
                if ask("Źródło wiadomości: k = klawiatura, p = plik", "k").lower().startswith("p"):
                    fpath = Path(ask("Plik z wiadomością"))
                    data, fname = fpath.read_bytes(), fpath.name
                else:
                    print("Wpisz wiadomość (pusta linia kończy):")
                    lines = []
                    while (line := input()) != "":
                        lines.append(line)
                    data, fname = "\n".join(lines).encode("utf-8"), None
                do_embed(src, dst, data, params, password, fname)
            elif choice == "5":
                path = ask("Obraz ze steganogramem (*.bmp)")
                arr, _ = S.load_image(path)
                hdr = S.read_header(arr)
                if hdr is None:
                    raise S.NoMessageError("Obraz nie zawiera wiadomości (brak znacznika STEG).")
                params, length = hdr[0], hdr[1]
                print(f"Znaleziono wiadomość: {length} B, {params.describe()}")
                password = getpass.getpass("Hasło: ") if (params.encrypt or params.random_order) else ""
                res = S.lsb_extract(arr, password)
                if res.is_file:
                    print(f"Ukryty plik: {res.filename} ({len(res.data)} B)")
                    out = ask("Zapisz jako", res.filename or "wiadomosc.bin")
                    Path(out).write_bytes(res.data)
                    print(f"{GRN}Zapisano {out}{RST}")
                else:
                    print(f"{BOLD}Wiadomość:{RST}\n{res.text}")
                    if ask_yes("Zapisać wiadomość do pliku?"):
                        out = ask("Nazwa pliku", "wiadomosc.txt")
                        Path(out).write_bytes(res.data)
                        print(f"{GRN}Zapisano {out}{RST}")
            elif choice == "6":
                src = ask("Obraz-nośnik (*.bmp)")
                dst = ask("Plik wynikowy", str(Path(src).with_name(Path(src).stem + "_pw.bmp")))
                key = getpass.getpass("Klucz: ")
                ident = ask("Identyfikator (krótki tekst, może być pusty)", "")
                do_pw_embed(src, dst, key, ident, int(ask("δ (siła znaku)", "3")))
            elif choice == "7":
                path = ask("Obraz (*.bmp)")
                key = getpass.getpass("Klucz: ")
                do_pw_detect(path, key, int(ask("Długość identyfikatora [B]", "0")))
            else:
                print("Nieznana opcja.")
        except (S.StegoError, OSError, ValueError) as e:
            print(f"{RED}Błąd: {e}{RST}")
        except (KeyboardInterrupt, EOFError):
            print("\nPrzerwano.")
            return


# --------------------------------------------------------------------------- #
#  Wiersz poleceń
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aplikacja.py", description=f"{APP_NAME} – steganografia LSB i patchwork w plikach BMP. "
                                "Bez argumentów uruchamia menu interaktywne.")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("info", help="opis aplikacji i algorytmów")

    c = sub.add_parser("pojemnosc", help="pojemność obrazu")
    c.add_argument("obraz")
    c.add_argument("--bity", default="0")
    c.add_argument("--kanaly", default="RGB")

    e = sub.add_parser("ukryj", help="ukryj wiadomość metodą LSB")
    e.add_argument("nosnik")
    e.add_argument("wynik")
    g = e.add_mutually_exclusive_group(required=True)
    g.add_argument("--tekst")
    g.add_argument("--plik")
    e.add_argument("--bity", default="0", help="bity do modyfikacji, np. 0 lub 0,1,2")
    e.add_argument("--kanaly", default="RGB")
    e.add_argument("--pionowo", action="store_true", help="zapis kolumnami")
    e.add_argument("--losowo", action="store_true", help="pseudolosowa kolejność pikseli")
    e.add_argument("--szyfruj", action="store_true", help="szyfrowanie AES-256-GCM")
    e.add_argument("--haslo", default="")

    x = sub.add_parser("odczytaj", help="odczytaj wiadomość LSB")
    x.add_argument("obraz")
    x.add_argument("--haslo", default="")
    x.add_argument("--zapisz", help="zapisz wiadomość do pliku")

    pe = sub.add_parser("pw-oznacz", help="patchwork: osadź znak wodny")
    pe.add_argument("nosnik")
    pe.add_argument("wynik")
    pe.add_argument("--klucz", required=True)
    pe.add_argument("--id", default="")
    pe.add_argument("--delta", type=int, default=3)

    pd = sub.add_parser("pw-wykryj", help="patchwork: wykryj znak wodny")
    pd.add_argument("obraz")
    pd.add_argument("--klucz", required=True)
    pd.add_argument("--dl-id", type=int, default=0)
    return p


def cli(argv: list[str]) -> int:
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "info":
            print(INFO + "\n" + HELP)
        elif a.cmd == "pojemnosc":
            print_capacity(a.obraz, S.LsbParams(parse_planes(a.bity), a.kanaly.upper()))
        elif a.cmd == "ukryj":
            params = S.LsbParams(parse_planes(a.bity), a.kanaly.upper(), a.pionowo, a.losowo, a.szyfruj)
            if a.plik:
                data, fname = Path(a.plik).read_bytes(), Path(a.plik).name
            else:
                data, fname = a.tekst.encode("utf-8"), None
            do_embed(a.nosnik, a.wynik, data, params, a.haslo, fname)
        elif a.cmd == "odczytaj":
            res = do_extract(a.obraz, a.haslo)
            print(f"Parametry: {res.params.describe()}")
            if res.is_file:
                out = a.zapisz or res.filename or "wiadomosc.bin"
                Path(out).write_bytes(res.data)
                print(f"Ukryty plik {res.filename!r} ({len(res.data)} B) zapisano jako {out}")
            else:
                print(f"Wiadomość ({len(res.data)} B):\n{res.text}")
                if a.zapisz:
                    Path(a.zapisz).write_bytes(res.data)
                    print(f"Zapisano do {a.zapisz}")
        elif a.cmd == "pw-oznacz":
            do_pw_embed(a.nosnik, a.wynik, a.klucz, a.id, a.delta)
        elif a.cmd == "pw-wykryj":
            do_pw_detect(a.obraz, a.klucz, a.dl_id)
        return 0
    except (S.StegoError, OSError) as e:
        print(f"{RED}Błąd: {e}{RST}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(cli(sys.argv[1:]))
    menu()
