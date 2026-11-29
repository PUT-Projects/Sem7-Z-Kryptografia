### wiadomość jawna `message2.txt`

> Ciąg ma 43512 bitów – testowano pierwsze 20000 bitów.

| Test | Statystyka | Wymaganie | Wynik |
|---|---|---|---|
| pojedynczych bitów | jedynek = 9064, zer = 10936 | 9726 ≤ jedynek ≤ 10274 | NIE (NIESPEŁNIONY) |
| serii | tabela poniżej | wszystkie liczności w przedziałach | NIE (NIESPEŁNIONY) |
| długiej serii | najdłuższa seria = 11 | < 26 | TAK (SPEŁNIONY) |
| pokerowy | X = 794.08 | 2,16 < X < 46,17 | NIE (NIESPEŁNIONY) |

Test serii – liczba serii danej długości:

| długość | zera | jedynki | przedział | OK |
|---|---:|---:|---|:---:|
| 1 | 1950 | 2462 | 2315–2685 | NIE |
| 2 | 1239 | 1089 | 1114–1386 | NIE |
| 3 | 654 | 707 | 527–723 | TAK |
| 4 | 330 | 270 | 240–384 | TAK |
| 5 | 261 | 86 | 103–209 | NIE |
| 6+ | 305 | 125 | 103–209 | NIE |

Test pokerowy – f(i) = [458, 214, 399, 546, 356, 342, 370, 259, 459, 341, 236, 148, 115, 113, 400, 244]

**Wynik łączny: NIE (NIESPEŁNIONY)**
