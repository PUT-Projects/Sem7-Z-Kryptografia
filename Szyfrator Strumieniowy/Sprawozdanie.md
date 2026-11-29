
# Badanie własności pseudolosowych ciągów binarnych

> Cel ćwiczenia: zapoznanie się z własnościami losowymi ciągów binarnych, badaniem ich losowości,
> metodą generacji ciągów oraz szyfratorem strumieniowym.

## 0. Pliki i uruchomienie

```
bbs.py                generator BBS + odczyt/zapis plików z bitami        (zadanie 1)
fips.py               4 testy FIPS 140-2                                  (zadanie 2)
stream_cipher.py      szyfrator strumieniowy                              (zadanie 3)
generuj_dane.py       generuje wszystkie ciągi BBS do dane/ciagi_bbs/     (zadania 4, 8)
przelicz_wyniki.py    FIPS dla ciągów + szyfrowanie wiadomości            (zadania 5, 7)
uruchom_nist_sts.sh   uruchamia pakiet NIST STS (Linux / WSL)             (zadanie 9)
nist_podsumowanie.py  tabela p-wartości z wyników NIST STS                (zadanie 9)
pdf/                  polecenie i materiały do zadania

dane/                 DANE WEJŚCIOWE
  wiadomosci/         wiadomości jawne: message1.txt, message2.txt, message3.txt
  ciagi_bbs/          ciągi BBS (.bin, 8 bitów na bajt) i parametry.md (n, a, p, q każdego ciągu)

wyniki/               DANE WYJŚCIOWE
  fips/               raport FIPS 140-2 dla każdego ciągu i podsumowanie.md
  szyfrogramy/        szyfrogram, odszyfrowana wiadomość, raporty FIPS wiadomości i szyfrogramu
  nist_sts/           wyniki pakietu NIST STS 2.1.2 i podsumowanie.md
```

Odtworzenie wszystkich wyników (Python 3.13, bez dodatkowych bibliotek; NIST STS w WSL):

```
py .\generuj_dane.py
py .\przelicz_wyniki.py
wsl bash uruchom_nist_sts.sh <katalog_sts-2.1.2>
py .\nist_podsumowanie.py
```

## 1. Zaimplementować generator ciągów binarnych BBS

Generator znajduje się w pliku `bbs.py`. Zgodnie z algorytmem z `GeneratorBBS.pdf`:

- n = p·q to **liczba Bluma**: p i q są różnymi liczbami pierwszymi, p ≡ q ≡ 3 (mod 4);
- ziarno a spełnia NWD(a, n) = 1;
- x₀ = a² mod n, następnie dla i = 1..r: xᵢ = xᵢ₋₁² mod n, a bitem wyjściowym bᵢ jest najmłodszy bit xᵢ.

Liczby pierwsze p, q są losowane (`generate_blum_prime`) i sprawdzane testem Millera-Rabina
(`is_probable_prime`, 40 rund – prawdopodobieństwo pomyłki < 4⁻⁴⁰). Obliczenia wykonuje się na liczbach
całkowitych dowolnej długości (typ `int` w Pythonie), więc moduł może mieć tysiące bitów.

```
py .\bbs.py 512 20000 -o .\dane\ciagi_bbs\test.bin   # losowa liczba Bluma (512 b), ciąg 20 000 bitów do pliku
py .\bbs.py 713 239 20                               # podane n = 23·31, a i długość ciągu
```

Przykład dla n = 713, a = 239: `01111000111000101111`.

## 2. Zaimplementować 4 testy statystyczne według FIPS 140-2

Implementacja testów znajduje się w pliku `fips.py`:

| Test | Statystyka | Warunek spełnienia (20 000 bitów) |
|---|---|---|
| pojedynczych bitów | liczba jedynek n₁ | 9725 < n₁ < 10275 |
| serii | liczba serii zer i jedynek o długości 1, 2, 3, 4, 5, ≥ 6 | każda liczność w przedziale z normy |
| długiej serii | długość najdłuższej serii | < 26 |
| pokerowy | X = 16/5000 · Σ f(i)² − 5000 (segmenty 4-bitowe) | 2,16 < X < 46,17 |

Wynik każdego testu zawiera obliczone statystyki i odpowiedź TAK/NIE (SPEŁNIONY/NIESPEŁNIONY).
Wejście: plik `.txt` z ciągiem znaków 0/1 (białe znaki i nowe linie są pomijane) albo plik binarny
(8 bitów na bajt). Ciąg krótszy niż 20 000 bitów jest odrzucany z informacją, ilu bitów brakuje;
dla dłuższego program pyta, czy obciąć go do pierwszych 20 000 bitów, czy wybrać podciąg od podanej pozycji.

```
py .\fips.py .\ciag.txt
py .\fips.py .\dane\ciagi_bbs\bbs2048_20k.bin
py .\fips.py .\dane\ciagi_bbs\bbs2048_1M.bin --start 0     # podciąg od pozycji 0 bez pytania
py .\fips.py .\dane\ciagi_bbs\bbs512_20k.bin --md raport.md  # dodatkowo raport w Markdown
py .\fips.py --bbs 512                                     # wygeneruj 20 000 bitów BBS i przetestuj
```

## 3. Zaimplementować szyfrator strumieniowy z wykorzystaniem generatora BBS

Implementacja: `stream_cipher.py`. Szyfrowanie i deszyfrowanie to ta sama operacja: `cᵢ = mᵢ ⊕ kᵢ`
oraz `mᵢ = cᵢ ⊕ kᵢ`, gdzie `kᵢ` to kolejne bity ciągu BBS. Wiadomością może być dowolny plik – program
sam zamienia go na bity (8 bitów na bajt, od najstarszego).

```
py .\stream_cipher.py <wejście> <klucz> <wyjście>
```

### Długość i okres klucza

- **Długość:** `stream_encode` odrzuca klucz krótszy od wiadomości (`ValueError`), więc każdy bit wiadomości
  ma własny bit klucza. Przykład z punktu 7: wiadomość 43 512 bitów, klucz 50 000 bitów.
- **Okres:** ciąg BBS jest okresowy – stany `xᵢ = xᵢ₋₁² mod n` należą do skończonego zbioru, więc w końcu
  zaczynają się powtarzać. Gdy okres jest krótszy od wiadomości, klucz się powtarza (jak przy ponownym
  użyciu klucza w szyfrze jednorazowym) i z dwóch fragmentów szyfrogramu zaszyfrowanych tym samym kluczem
  można policzyć XOR tekstów jawnych. Dla małych liczb Bluma okres jest bardzo krótki:

  | n = p·q | a | okres ciągu xᵢ |
  |---|---|---|
  | 21 = 3·7 | 5 | 2 |
  | 33 = 3·11 | 5 | 4 |
  | 209 = 11·19 | 10 | 6 |
  | 713 = 23·31 | 239 | 20 |

  Okres dzieli λ(λ(n)) (λ – funkcja Carmichaela), więc rośnie razem z n. Dlatego używa się modułów
  rzędu 512–4096 bitów: okres jest wtedy astronomicznie długi w porównaniu z wiadomością. Ta gwarancja
  (i bezpieczeństwo oparte na trudności faktoryzacji n) wymaga, żeby p i q były **pierwsze** – patrz punkt 4.

## 4. Wygenerować 3 różne ciągi binarne o długości 20 000 bitów

Wszystkie ciągi generuje `generuj_dane.py` (do `dane/ciagi_bbs/`). Każdy ciąg ma własną, losową liczbę
Bluma; ziarno generatora liczb losowych jest stałe (nazwa pliku), więc ponowne uruchomienie daje te same
pliki. Wygenerowano 5 ciągów (3 wymagane + 2 dodatkowe, w tym ciąg z punktu 8):

| Plik | Moduł n | Długość ciągu |
|---|---:|---:|
| `bbs512_20k.bin` | 512 bitów | 20 000 bitów |
| `bbs1024_20k.bin` | 1024 bity | 20 000 bitów |
| `bbs2048_20k.bin` | 2048 bitów | 20 000 bitów |
| `bbs4096_50k.bin` | 4096 bitów | 50 000 bitów (klucz do punktu 7) |
| `bbs2048_1M.bin` | 2048 bitów | 1 000 000 bitów (punkt 8) |

Parametry n, a oraz czynniki p, q każdego ciągu są w [dane/ciagi_bbs/parametry.md](dane/ciagi_bbs/parametry.md)
(p i q podano tylko po to, żeby dało się sprawdzić poprawność liczby Bluma – w zastosowaniu są tajne).
Sprawdzono, że dla każdego ciągu n = p·q, p i q są pierwsze, p ≡ q ≡ 3 (mod 4), NWD(a, n) = 1,
a n nie ma dzielników mniejszych niż 100 000.

> **Poprawka danych.** Pierwsza wersja `generate_blum_a_pair` losowała p i q jako dowolne liczby
> ≡ 3 (mod 4), bez sprawdzania pierwszości – wygenerowane wtedy moduły nie były liczbami Bluma (np. moduł
> dawnego ciągu 1M dzielił się przez 3, 5 i 11). Dodatkowo stara wersja `generate_bbs_sequence` dopisywała
> na początku 2 bity spoza algorytmu (najmłodszy bit a i x₀). Wszystkie stare ciągi, szyfrogramy i wyniki
> zostały usunięte i wygenerowane od nowa poprawionym kodem; wszystkie wyniki poniżej dotyczą nowych danych.

## 5. Sprawdzić własności statystyczne wygenerowanych ciągów za pomocą FIPS 140-2

`py .\przelicz_wyniki.py` – dla ciągów dłuższych niż 20 000 bitów testowano pierwsze 20 000 bitów.
Raporty: `wyniki/fips/`.

| Ciąg | jedynek | serie | najdłuższa seria | X (poker) | Wynik |
|---|---:|:---:|---:|---:|---|
| `bbs512_20k.bin` | 9959 | TAK | 13 | 20.0064 | TAK (SPEŁNIONY) |
| `bbs1024_20k.bin` | 10159 | TAK | 13 | 22.7648 | TAK (SPEŁNIONY) |
| `bbs2048_20k.bin` | 10103 | TAK | 13 | 18.88 | TAK (SPEŁNIONY) |
| `bbs4096_50k.bin` | 9960 | TAK | 16 | 20.2816 | TAK (SPEŁNIONY) |
| `bbs2048_1M.bin` | 9919 | TAK | 21 | 12.6976 | TAK (SPEŁNIONY) |

Szczegóły dla każdego ciągu:

#### `bbs512_20k.bin`

| Test | Statystyka | Wymaganie | Wynik |
|---|---|---|---|
| pojedynczych bitów | jedynek = 9959, zer = 10041 | 9726 ≤ jedynek ≤ 10274 | TAK (SPEŁNIONY) |
| serii | tabela poniżej | wszystkie liczności w przedziałach | TAK (SPEŁNIONY) |
| długiej serii | najdłuższa seria = 13 | < 26 | TAK (SPEŁNIONY) |
| pokerowy | X = 20.0064 | 2,16 < X < 46,17 | TAK (SPEŁNIONY) |

Test serii – liczba serii danej długości:

| długość | zera | jedynki | przedział | OK |
|---|---:|---:|---|:---:|
| 1 | 2444 | 2458 | 2315–2685 | TAK |
| 2 | 1296 | 1281 | 1114–1386 | TAK |
| 3 | 588 | 625 | 527–723 | TAK |
| 4 | 311 | 289 | 240–384 | TAK |
| 5 | 155 | 152 | 103–209 | TAK |
| 6+ | 175 | 164 | 103–209 | TAK |

Test pokerowy – f(i) = [345, 302, 337, 307, 312, 274, 345, 315, 305, 299, 302, 324, 290, 290, 330, 323]

**Wynik łączny: TAK (SPEŁNIONY)**

#### `bbs1024_20k.bin`

| Test | Statystyka | Wymaganie | Wynik |
|---|---|---|---|
| pojedynczych bitów | jedynek = 10159, zer = 9841 | 9726 ≤ jedynek ≤ 10274 | TAK (SPEŁNIONY) |
| serii | tabela poniżej | wszystkie liczności w przedziałach | TAK (SPEŁNIONY) |
| długiej serii | najdłuższa seria = 13 | < 26 | TAK (SPEŁNIONY) |
| pokerowy | X = 22.7648 | 2,16 < X < 46,17 | TAK (SPEŁNIONY) |

Test serii – liczba serii danej długości:

| długość | zera | jedynki | przedział | OK |
|---|---:|---:|---|:---:|
| 1 | 2510 | 2402 | 2315–2685 | TAK |
| 2 | 1238 | 1242 | 1114–1386 | TAK |
| 3 | 611 | 640 | 527–723 | TAK |
| 4 | 291 | 355 | 240–384 | TAK |
| 5 | 164 | 164 | 103–209 | TAK |
| 6+ | 148 | 160 | 103–209 | TAK |

Test pokerowy – f(i) = [309, 296, 336, 302, 305, 297, 319, 349, 306, 286, 275, 335, 289, 323, 333, 340]

**Wynik łączny: TAK (SPEŁNIONY)**

#### `bbs2048_20k.bin`

| Test | Statystyka | Wymaganie | Wynik |
|---|---|---|---|
| pojedynczych bitów | jedynek = 10103, zer = 9897 | 9726 ≤ jedynek ≤ 10274 | TAK (SPEŁNIONY) |
| serii | tabela poniżej | wszystkie liczności w przedziałach | TAK (SPEŁNIONY) |
| długiej serii | najdłuższa seria = 13 | < 26 | TAK (SPEŁNIONY) |
| pokerowy | X = 18.88 | 2,16 < X < 46,17 | TAK (SPEŁNIONY) |

Test serii – liczba serii danej długości:

| długość | zera | jedynki | przedział | OK |
|---|---:|---:|---|:---:|
| 1 | 2545 | 2517 | 2315–2685 | TAK |
| 2 | 1297 | 1266 | 1114–1386 | TAK |
| 3 | 625 | 633 | 527–723 | TAK |
| 4 | 309 | 319 | 240–384 | TAK |
| 5 | 135 | 161 | 103–209 | TAK |
| 6+ | 140 | 155 | 103–209 | TAK |

Test pokerowy – f(i) = [280, 318, 288, 314, 335, 339, 316, 290, 287, 307, 295, 317, 344, 329, 327, 314]

**Wynik łączny: TAK (SPEŁNIONY)**

#### `bbs4096_50k.bin`

> Ciąg ma 50000 bitów – testowano pierwsze 20000 bitów.

| Test | Statystyka | Wymaganie | Wynik |
|---|---|---|---|
| pojedynczych bitów | jedynek = 9960, zer = 10040 | 9726 ≤ jedynek ≤ 10274 | TAK (SPEŁNIONY) |
| serii | tabela poniżej | wszystkie liczności w przedziałach | TAK (SPEŁNIONY) |
| długiej serii | najdłuższa seria = 16 | < 26 | TAK (SPEŁNIONY) |
| pokerowy | X = 20.2816 | 2,16 < X < 46,17 | TAK (SPEŁNIONY) |

Test serii – liczba serii danej długości:

| długość | zera | jedynki | przedział | OK |
|---|---:|---:|---|:---:|
| 1 | 2524 | 2588 | 2315–2685 | TAK |
| 2 | 1271 | 1185 | 1114–1386 | TAK |
| 3 | 627 | 643 | 527–723 | TAK |
| 4 | 305 | 327 | 240–384 | TAK |
| 5 | 148 | 153 | 103–209 | TAK |
| 6+ | 164 | 143 | 103–209 | TAK |

Test pokerowy – f(i) = [313, 280, 341, 334, 336, 322, 306, 343, 309, 298, 331, 284, 290, 311, 290, 312]

**Wynik łączny: TAK (SPEŁNIONY)**

#### `bbs2048_1M.bin`

> Ciąg ma 1000000 bitów – testowano pierwsze 20000 bitów.

| Test | Statystyka | Wymaganie | Wynik |
|---|---|---|---|
| pojedynczych bitów | jedynek = 9919, zer = 10081 | 9726 ≤ jedynek ≤ 10274 | TAK (SPEŁNIONY) |
| serii | tabela poniżej | wszystkie liczności w przedziałach | TAK (SPEŁNIONY) |
| długiej serii | najdłuższa seria = 21 | < 26 | TAK (SPEŁNIONY) |
| pokerowy | X = 12.6976 | 2,16 < X < 46,17 | TAK (SPEŁNIONY) |

Test serii – liczba serii danej długości:

| długość | zera | jedynki | przedział | OK |
|---|---:|---:|---|:---:|
| 1 | 2431 | 2484 | 2315–2685 | TAK |
| 2 | 1266 | 1221 | 1114–1386 | TAK |
| 3 | 667 | 673 | 527–723 | TAK |
| 4 | 278 | 282 | 240–384 | TAK |
| 5 | 168 | 163 | 103–209 | TAK |
| 6+ | 160 | 147 | 103–209 | TAK |

Test pokerowy – f(i) = [322, 332, 311, 301, 319, 309, 343, 302, 304, 314, 301, 284, 329, 286, 329, 314]

**Wynik łączny: TAK (SPEŁNIONY)**

## 6. Sprawdzić wyniki testów za pomocą implementacji Koleżanki/Kolegi

> **Do uzupełnienia.** Ciągi z `dane/ciagi_bbs/` (pliki binarne, 8 bitów na bajt, od najstarszego bitu)
> należy sprawdzić programem Koleżanki/Kolegi i porównać wyniki z tabelą z punktu 5 (liczba jedynek,
> liczności serii, najdłuższa seria, X). Przy poprawnych implementacjach statystyki powinny być identyczne.

## 7. Przygotować wiadomość jawną, zaszyfrować ją szyfratorem strumieniowym i sprawdzić własności losowe szyfrogramu

> Wiadomość jawna powinna być zakodowana co najmniej zero-jedynkowo, chyba że aplikacja szyfrująca ma
> możliwość konwersji.

Aplikacja ma możliwość konwersji: `stream_cipher.py` czyta wiadomość jako bajty i sama zamienia ją na bity.
Wiadomość: `dane/wiadomosci/message2.txt` (5 439 B = 43 512 bitów), klucz: `dane/ciagi_bbs/bbs4096_50k.bin`
(50 000 bitów, punkt 4). Te same kroki wykonuje `przelicz_wyniki.py`:

```
py .\stream_cipher.py .\dane\wiadomosci\message2.txt .\dane\ciagi_bbs\bbs4096_50k.bin .\wyniki\szyfrogramy\szyfrogram_message2.bin
py .\stream_cipher.py .\wyniki\szyfrogramy\szyfrogram_message2.bin .\dane\ciagi_bbs\bbs4096_50k.bin .\wyniki\szyfrogramy\odszyfrowane_message2.txt
py .\fips.py .\wyniki\szyfrogramy\szyfrogram_message2.bin --start 0
```

Odszyfrowana wiadomość jest identyczna z `message2.txt`. Wiadomość jawna **nie** zalicza testów (tekst ma
nierównomierny rozkład bitów i bajtów – w znakach ASCII, które przeważają w tekście, najstarszy bit to zawsze 0), a szyfrogram zalicza
wszystkie:

| Ciąg | jedynek | serie | najdłuższa seria | X (poker) | Wynik |
|---|---:|:---:|---:|---:|---|
| `message2.txt (jawna)` | 9064 | NIE | 11 | 794.08 | NIE (NIESPEŁNIONY) |
| `szyfrogram_message2.bin` | 10010 | TAK | 14 | 9.3056 | TAK (SPEŁNIONY) |

#### wiadomość jawna `message2.txt`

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

#### szyfrogram `szyfrogram_message2.bin`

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

## 8. Wygenerować generatorem BBS 1 ciąg o długości 1 000 000 bitów

Ciąg `dane/ciagi_bbs/bbs2048_1M.bin` – moduł 2048-bitowy, parametry w `dane/ciagi_bbs/parametry.md`
(generuje go `generuj_dane.py`, ok. 7 s).

## 9. Zbadać własności statystyczne tego ciągu za pomocą pakietu NIST

Użyto oficjalnego pakietu **NIST Statistical Test Suite (STS) 2.1.2** – implementacji w języku C
udostępnionej przez NIST razem z dokumentem SP 800-22 Rev. 1a
(https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software, plik `sts-2_1_2.zip`).

### 9.1 Uruchomienie

Pakiet kompiluje się poleceniem `make` w systemie Linux (tu: Ubuntu w WSL na Windows 11). Program `assess`
jest interaktywny; skrypt `uruchom_nist_sts.sh` podaje mu odpowiedzi i kopiuje wyniki do `wyniki/nist_sts/`:

```
./assess 1000000            # długość ciągu n = 1 000 000 bitów
0                           # wejście: plik
data/bbs2048_1M.bin
1                           # wszystkie 15 testów
0                           # domyślne parametry testów
1                           # liczba ciągów (bitstreams) = 1
1                           # format pliku: binarny
```

Domyślne parametry pakietu: Block Frequency M = 128, Non-overlapping Template m = 9 (148 szablonów),
Overlapping Template m = 9, Approximate Entropy m = 10, Serial m = 16, Linear Complexity M = 500.
Poziom istotności α = 0,01: test jest zaliczony, gdy p-wartość ≥ 0,01. Testy z wieloma p-wartościami
(szablony, stany błądzenia losowego) oceniono regułą proporcji z SP 800-22, rozdz. 4.2.1.

Raport pakietu: [wyniki/nist_sts/finalAnalysisReport.txt](wyniki/nist_sts/finalAnalysisReport.txt),
p-wartości i statystyki każdego testu: `wyniki/nist_sts/<test>/results.txt` i `stats.txt`,
tabela poniżej: `wyniki/nist_sts/podsumowanie.md` (`nist_podsumowanie.py`).

### 9.2 Wyniki dla ciągu `bbs2048_1M.bin`

| Test | p-wartość | Wynik (α = 0,01) | Uwagi |
|---|---:|:---:|---|
| Frequency (Monobit) | 0.499041 | TAK |  |
| Block Frequency (M = 128) | 0.176945 | TAK |  |
| Cumulative Sums | 0.696084 / 0.864560 | TAK | forward / reverse |
| Runs | 0.592274 | TAK |  |
| Longest Run of Ones | 0.355863 | TAK |  |
| Binary Matrix Rank | 0.444798 | TAK |  |
| Discrete Fourier Transform | 0.295498 | TAK |  |
| Non-overlapping Template (m = 9) | min 0.013841 | TAK | 148/148 szablonów z p ≥ 0,01 (wymagane ≥ 96,55 %) |
| Overlapping Template (m = 9) | 0.132450 | TAK |  |
| Maurer's Universal | 0.444640 | TAK |  |
| Approximate Entropy (m = 10) | 0.253459 | TAK |  |
| Random Excursions | – | nie dotyczy | J = 298 cykli < 500 – test niewykonalny dla tego ciągu (SP 800-22, 2.14.7) |
| Random Excursions Variant | – | nie dotyczy | J = 298 cykli < 500 – test niewykonalny dla tego ciągu (SP 800-22, 2.14.7) |
| Linear Complexity (M = 500) | 0.486558 | TAK |  |
| Serial (m = 16) | 0.103688 / 0.097307 | TAK | p1 / p2 |

**Zaliczone: 13 / 13 wykonalnych testów.**

Testy Random Excursions i Random Excursions Variant wymagają, żeby błądzenie losowe (sumy częściowe ciągu
±1) wróciło do zera co najmniej 500 razy. Dla tego ciągu J = 298, więc pakiet uznał oba testy za
niewykonalne („TEST NOT APPLICABLE”). To nie jest oznaka nielosowości: liczba powrotów do zera dla
losowego ciągu 10⁶ bitów jest rzędu √n (średnio ok. √(2n/π) ≈ 800) i dość często bywa mniejsza niż 500 (SP 800-22 przewiduje ten przypadek).

### 9.3 Wnioski

- Ciągi z generatora BBS (z poprawnymi liczbami Bluma) zaliczyły wszystkie testy FIPS 140-2, a ciąg
  1 000 000 bitów – wszystkie 13 wykonalnych testów pakietu NIST STS 2.1.2 przy α = 0,01. Testy nie
  wykazały odstępstw od losowości.
- Szyfrogram ma własności statystyczne ciągu losowego, choć wiadomość jawna ich nie ma – klucz BBS
  „zakrywa” strukturę tekstu.
- Zaliczenie testów statystycznych jest warunkiem koniecznym, ale nie wystarczającym dla generatora
  kryptograficznego: stara wersja generatora z modułami niebędącymi liczbami Bluma (punkt 4) również
  przechodziła testy, a jej bezpieczeństwo i gwarancje okresu nie miały uzasadnienia.
