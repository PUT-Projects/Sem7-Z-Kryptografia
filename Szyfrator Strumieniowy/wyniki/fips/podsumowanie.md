# FIPS 140-2 – podsumowanie

Pierwsze 20 000 bitów każdego ciągu. Pełne raporty w plikach obok.

| Ciąg | jedynek | serie | najdłuższa seria | X (poker) | Wynik |
|---|---:|:---:|---:|---:|---|
| `bbs512_20k.bin` | 9959 | TAK | 13 | 20.0064 | TAK (SPEŁNIONY) |
| `bbs1024_20k.bin` | 10159 | TAK | 13 | 22.7648 | TAK (SPEŁNIONY) |
| `bbs2048_20k.bin` | 10103 | TAK | 13 | 18.88 | TAK (SPEŁNIONY) |
| `bbs4096_50k.bin` | 9960 | TAK | 16 | 20.2816 | TAK (SPEŁNIONY) |
| `bbs2048_1M.bin` | 9919 | TAK | 21 | 12.6976 | TAK (SPEŁNIONY) |

## Szyfrowanie (`message2.txt`, klucz `bbs4096_50k.bin`)

- wiadomość: 43512 bitów, klucz: 50000 bitów
- odszyfrowana wiadomość identyczna z oryginałem: TAK

| Ciąg | jedynek | serie | najdłuższa seria | X (poker) | Wynik |
|---|---:|:---:|---:|---:|---|
| `message2.txt (jawna)` | 9064 | NIE | 11 | 794.08 | NIE (NIESPEŁNIONY) |
| `szyfrogram_message2.bin` | 10010 | TAK | 14 | 9.3056 | TAK (SPEŁNIONY) |
