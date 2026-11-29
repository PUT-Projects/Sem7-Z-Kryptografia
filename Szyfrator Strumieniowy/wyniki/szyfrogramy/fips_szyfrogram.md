### szyfrogram `szyfrogram_message2.bin`

> Ciąg ma 43512 bitów – testowano pierwsze 20000 bitów.

| Test | Statystyka | Wymaganie | Wynik |
|---|---|---|---|
| pojedynczych bitów | jedynek = 10010, zer = 9990 | 9726 ≤ jedynek ≤ 10274 | TAK (SPEŁNIONY) |
| serii | tabela poniżej | wszystkie liczności w przedziałach | TAK (SPEŁNIONY) |
| długiej serii | najdłuższa seria = 14 | < 26 | TAK (SPEŁNIONY) |
| pokerowy | X = 9.3056 | 2,16 < X < 46,17 | TAK (SPEŁNIONY) |

Test serii – liczba serii danej długości:

| długość | zera | jedynki | przedział | OK |
|---|---:|---:|---|:---:|
| 1 | 2496 | 2537 | 2315–2685 | TAK |
| 2 | 1251 | 1214 | 1114–1386 | TAK |
| 3 | 639 | 613 | 527–723 | TAK |
| 4 | 340 | 313 | 240–384 | TAK |
| 5 | 138 | 180 | 103–209 | TAK |
| 6+ | 144 | 150 | 103–209 | TAK |

Test pokerowy – f(i) = [319, 300, 339, 335, 308, 317, 302, 289, 297, 307, 297, 319, 308, 323, 319, 321]

**Wynik łączny: TAK (SPEŁNIONY)**
