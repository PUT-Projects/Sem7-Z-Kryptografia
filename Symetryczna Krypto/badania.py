"""
Zadania 5–9: szyfrowanie wiadomości testowych we wszystkich trybach, weryfikacja
deszyfrowania, modyfikacje szyfrogramów i analiza skutków.

Uruchomienie:  python badania.py
Wyniki:        wyniki/badania.html  (pełny raport z kolorowaniem bloków, HEX i bity)
               wyniki/badania.md    (tabele zbiorcze do sprawozdania)
"""
from __future__ import annotations

import html
from pathlib import Path

import modyfikacje as M
import tryby
from tryby import BLOCK, blocks

OUT = Path(__file__).parent / "wyniki"

# Parametry ustalone (powtarzalność badań). W aplikacji.py ustala je użytkownik.
KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")   # klucz z FIPS-197 / SP 800-38A
IV = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
PADDING = "PKCS7"
MOD_BLOCK = 1  # modyfikujemy blok C1 (drugi blok szyfrogramu)

WIADOMOSCI = {
    "Wiadomość podstawowa (kilka bloków)":
        "Badanie jakosci szyfrow blokowych: AES-128 w trybach ECB, CBC oraz CTR. Test 123",
    "Jednakowe znaki":
        "A" * 64,
    "Kolejne znaki alfabetu":
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",
    "Prosty znany tekst":
        "Litwo! Ojczyzno moja! ty jestes jak zdrowie. Ile cie trzeba cenic, ten tylko sie dowie, kto cie stracil.",
}

# --------------------------------------------------------------------------- #
#  Prezentacja
# --------------------------------------------------------------------------- #
ANSI = ["\033[30;46m", "\033[30;43m"]
RST = "\033[0m"


def ansi_hex(data: bytes) -> str:
    return " ".join(f"{ANSI[i % 2]}{b.hex(' ')}{RST}" for i, b in enumerate(blocks(data)))


def printable(b: bytes) -> str:
    return "".join(chr(x) if 32 <= x < 127 else "·" for x in b)


def h_blocks(data: bytes, cls="c", ref: bytes | None = None, analysis=None, bits=False) -> str:
    """Tabela HTML: bloki na przemian kolorowane; opcjonalnie porównanie bajtów z `ref`."""
    rows = []
    for i, b in enumerate(blocks(data)):
        st = analysis[i]["stan"] if analysis and i < len(analysis) else None
        cells = []
        for k, x in enumerate(b):
            bad = ref is not None and st == "BAD" and (i * BLOCK + k >= len(ref) or ref[i * BLOCK + k] != x)
            cells.append(f'<span class="{"bad" if bad else ""}">{x:02x}</span>')
        hexs = " ".join(cells)
        extra = ""
        if bits:
            extra = f'<td class="bits">{" ".join(f"{x:08b}" for x in b)}</td>'
        tag = ""
        if analysis and i < len(analysis):
            tag = f'<td class="st {st}">{html.escape(analysis[i]["opis"])}</td>'
        rows.append(f'<tr class="{cls}{i % 2}"><td class="idx">{cls.upper()}{i}</td>'
                    f'<td class="hex">{hexs}</td><td class="txt">{html.escape(printable(b))}</td>{extra}{tag}</tr>')
    return '<table class="blk">' + "".join(rows) + "</table>"


CSS = """
body{font-family:Segoe UI,Arial,sans-serif;margin:24px;max-width:1500px;color:#222}
h1{font-size:22px} h2{border-bottom:2px solid #446;padding-bottom:4px;margin-top:40px}
h3{margin-top:26px;color:#335} h4{margin:14px 0 4px}
table.blk{border-collapse:collapse;font-family:Consolas,monospace;font-size:12.5px;margin:4px 0}
table.blk td{padding:2px 8px;white-space:nowrap}
.p0{background:#dff0ff}.p1{background:#fff3cf}.c0{background:#e3f7e3}.c1{background:#f9e2f3}
.d0{background:#eef}.d1{background:#ffe}
.idx{font-weight:bold;color:#555}.txt{color:#333}.bits{font-size:11px;color:#444}
.bad{background:#e33;color:#fff;border-radius:2px}
.st.OK{color:#080}.st.MOVED{color:#b60;font-weight:bold}.st.BAD{color:#c00;font-weight:bold}
table.sum{border-collapse:collapse;font-size:13px}
table.sum td,table.sum th{border:1px solid #bbb;padding:3px 8px}
table.sum th{background:#446;color:#fff}
.note{font-size:12px;color:#a00}.okv{color:#080;font-weight:bold}
code{background:#f2f2f2;padding:1px 4px}
@page{size:A4 landscape;margin:8mm}
@media print{
  *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body{margin:0;max-width:none;zoom:0.72}
  h2{break-before:page} h2:first-of-type{break-before:auto}
  h3,h4{break-after:avoid} tr,table.sum{break-inside:avoid}
}
"""


# --------------------------------------------------------------------------- #
def main():
    OUT.mkdir(exist_ok=True)
    H = [f"<!doctype html><html lang='pl'><meta charset='utf-8'><title>Badanie jakości szyfrów blokowych</title>"
         f"<style>{CSS}</style><body>",
         "<h1>Badanie jakości szyfrów blokowych – AES-128, tryby ECB / CBC / CTR</h1>",
         f"<p>Klucz: <code>{KEY.hex()}</code> &nbsp; IV / nonce (licznik początkowy): <code>{IV.hex()}</code> "
         f"&nbsp; Dopełnienie (ECB, CBC): <code>{PADDING}</code> &nbsp; Modyfikowany blok szyfrogramu: "
         f"<code>C{MOD_BLOCK}</code></p>",
         "<p>Alfabet wejściowy i wyjściowy: dowolne bajty 0x00–0xFF (tekst kodowany w UTF-8). "
         "Kolumna tekstowa pokazuje znaki ASCII 32–126, pozostałe bajty jako „·”. "
         "Bajty zaznaczone na czerwono różnią się od wiadomości oryginalnej na tej samej pozycji.</p>"]
    MD = []
    summary = {}  # (wiadomość, tryb, modyfikacja) -> opis

    for title, text in WIADOMOSCI.items():
        pt = text.encode("utf-8")
        print(f"\n\033[1m=== {title} ({len(pt)} B, {len(pt) / BLOCK:.2f} bloku) ===\033[0m")
        print("  P  :", ansi_hex(pt))
        H.append(f"<h2>{html.escape(title)}</h2><p>„{html.escape(text)}” – {len(pt)} B "
                 f"({(len(pt) + BLOCK - 1) // BLOCK} bloków, ostatni {len(pt) % BLOCK or BLOCK} B)</p>")
        H.append("<h4>Wiadomość jawna (HEX, tekst, bity)</h4>" + h_blocks(pt, "p", bits=True))

        for mname, cls in tryby.MODES.items():
            mode = cls(KEY, None if mname == "ECB" else IV, padding=PADDING)
            ct = mode.encrypt(pt)
            dec = mode.decrypt(ct)
            ok = dec == pt
            print(f"  {mname}:", ansi_hex(ct), " deszyfrowanie:", "\033[32mOK\033[0m" if ok else "\033[31mBŁĄD\033[0m")
            ref = mode.decrypt_raw(ct)  # oryginał z dopełnieniem – punkt odniesienia dla analizy blokowej
            cb = blocks(ct)
            dup = len(cb) - len(set(cb))

            H.append(f"<h3>Tryb {mname}</h3>")
            H.append(f"<p>Para wiadomość jawna / szyfrogram ({len(ct)} B). Weryfikacja deszyfrowania: "
                     f"<span class='okv'>{'POPRAWNE' if ok else 'BŁĘDNE'}</span>"
                     + (f" &nbsp; <b style='color:#c00'>Powtórzone bloki szyfrogramu: {dup}</b>" if dup else "")
                     + "</p>")
            H.append("<h4>Szyfrogram</h4>" + h_blocks(ct, "c", bits=(title == list(WIADOMOSCI)[0])))

            for code, desc, mct in M.modyfikacje(ct, MOD_BLOCK):
                raw, note = M.odszyfruj_bezpiecznie(mode, mct)
                an = M.analiza_blokow(ref, raw)
                s = M.podsumuj(an, ref, raw)
                if "BŁĄD: długość" in note:
                    s = "odrzucony (zła długość); " + s
                if "BŁĄD dopełnienia" in note:
                    s += "; zły padding"
                summary[(title, mname, code)] = s
                H.append(f"<h4>7{code[0]}) {html.escape(desc)} → szyfrogram {len(mct)} B</h4>")
                H.append("<div>Zmodyfikowany szyfrogram:</div>" + h_blocks(mct, "c"))
                H.append("<div>Wynik deszyfrowania (porównanie z oryginałem):"
                         + (f" <span class='note'>{html.escape(note)}</span>" if note else "") + "</div>"
                         + h_blocks(raw, "d", ref=ref, analysis=an))

    mods = [(c, d) for c, d, _ in M.modyfikacje(bytes(64), MOD_BLOCK)]
    MD.append(f"Klucz `{KEY.hex()}`, IV `{IV.hex()}`, dopełnienie {PADDING}, modyfikowany blok C{MOD_BLOCK}.\n")
    MD.append("Oznaczenia: *OK* – blok zgodny z oryginałem na tej samej pozycji, *przes.* – blok nienaruszony, "
              "ale na innej pozycji (np. po usunięciu/powieleniu bloku), *uszk.* – blok zniekształcony.\n")
    H.append("<h2>Podsumowanie modyfikacji</h2>")
    for title in WIADOMOSCI:
        MD.append(f"\n### {title}\n")
        MD.append("| Modyfikacja | " + " | ".join(tryby.MODES) + " |")
        MD.append("|---|" + "---|" * len(tryby.MODES))
        H.append(f"<h3>{html.escape(title)}</h3><table class='sum'><tr><th>Modyfikacja</th>"
                 + "".join(f"<th>{m}</th>" for m in tryby.MODES) + "</tr>")
        for code, desc in mods:
            cells = [summary[(title, m, code)] for m in tryby.MODES]
            MD.append(f"| 7{code[0]}) {desc} | " + " | ".join(cells) + " |")
            H.append(f"<tr><td>7{code[0]}) {html.escape(desc)}</td>"
                     + "".join(f"<td>{html.escape(c)}</td>" for c in cells) + "</tr>")
        H.append("</table>")

    H.append("</body></html>")
    (OUT / "badania.html").write_text("\n".join(H), encoding="utf-8")
    (OUT / "badania.md").write_text("\n".join(MD) + "\n", encoding="utf-8")
    print(f"\nZapisano: {OUT / 'badania.html'} oraz {OUT / 'badania.md'}")


if __name__ == "__main__":
    main()
