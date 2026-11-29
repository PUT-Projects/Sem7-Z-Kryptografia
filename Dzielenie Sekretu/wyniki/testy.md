# Kryptografia wizualna – wyniki testów

Wygenerowano skryptem `testy.py`. Konwencja na rysunkach: czarny = 1, biały = 0. Do rysunków użyto stałego ziarna RNG (2026) dla powtarzalności; aplikacja domyślnie losuje ziarno z systemowego CSPRNG.

## T1. Przykład z materiałów – litera „L” (3×4 piksele)

Schemat **1x2**: udział 6×4, rekonstrukcja po redukcji = sekret: ✅

![L 1x2](T1_L_1x2.png)

Schemat **2x2**: udział 6×8, rekonstrukcja po redukcji = sekret: ✅

![L 2x2](T1_L_2x2.png)

## T2. Wersja najprostsza – schemat 1×2, 2 udziały (zadanie 1)

Obraz `obrazy/sekret_tekst.png` (300×110, czarno-biały). Udziały mają rozmiar 600×110 – obraz jest rozciągnięty 2× w poziomie (brak korekcji formatu), a białe tło po nałożeniu jest szare (zaszumienie pozostawione).

| Sprawdzenie | Wynik |
|---|---|
| piksel czarny → po nałożeniu oba subpiksele czarne | ✅ |
| piksel biały → po nałożeniu dokładnie 1 z 2 subpikseli czarny | ✅ |
| redukcja szumu odtwarza sekret bit w bit | ✅ |
| każdy blok udziału ma dokładnie 1 czarny subpiksel | ✅ |

![1x2](T2_1x2_zestawienie.png)

Pliki pojedyncze: `T2_1x2_sekret.png`, `T2_1x2_udzial1.png`, `T2_1x2_udzial2.png`, `T2_1x2_nalozenie.png`, `T2_1x2_redukcja.png`.

## T3. Rozszerzenie – schemat 2×2 (korekcja zniekształcenia formatu)

| Sprawdzenie | Wynik |
|---|---|
| piksel czarny → 4/4 subpiksele czarne | ✅ |
| piksel biały → 2/4 subpiksele czarne | ✅ |
| redukcja szumu odtwarza sekret | ✅ |
| użyto wszystkich 6 wzorów 2×2 | ✅ |

![2x2](T3_2x2_zestawienie.png)

## T4. Rozszerzenie – schemat (n, n) dla n = 3 i 4 udziałów

**n = 3** (blok 2×2, udział 600×220):

| Sprawdzenie | Wynik |
|---|---|
| wszystkie 3: czarny → 4/4, biały → 3/4 czarnych subpikseli | ✅ |
| redukcja szumu odtwarza sekret | ✅ |
| 2 udziały: liczba czarnych subpikseli w bloku – piksel biały: [3], czarny: [3] (z 4) | ✅ |
| 2 udziały po „redukcji” – identyczne dla bieli i czerni (nic nie widać) | ✅ |

![3x3](T4_3x3_zestawienie.png)

**n = 4** (blok 2×4, udział 1200×220):

| Sprawdzenie | Wynik |
|---|---|
| wszystkie 4: czarny → 8/8, biały → 7/8 czarnych subpikseli | ✅ |
| redukcja szumu odtwarza sekret | ✅ |
| 3 udziały: liczba czarnych subpikseli w bloku – piksel biały: [7], czarny: [7] (z 8) | ✅ |
| 3 udziały po „redukcji” – identyczne dla bieli i czerni (nic nie widać) | ✅ |

![4x4](T4_4x4_zestawienie.png)

## T5. Rozszerzenie – obrazy kolorowe i w skali szarości (progowanie)

`obrazy/kolorowy.png` – próg Otsu = 147; rekonstrukcja (Otsu) = sekret binarny: ✅, (dithering): ✅

![kolorowy](T5_kolorowy.png)

`obrazy/szary.png` – próg Otsu = 150; rekonstrukcja (Otsu) = sekret binarny: ✅, (dithering): ✅

![szary](T5_szary.png)

## T6. Bezpieczeństwo – czy pojedynczy udział (lub n−1 udziałów) coś ujawnia?

Dla każdego schematu sekret = `sekret_tekst.png`. Dla każdego udziału (i każdego zbioru n−1 udziałów) budujemy tablicę kontyngencji *kolor piksela sekretu × wzór bloku* i wykonujemy test χ² niezależności. Duże p (> 0,05) = brak podstaw do odrzucenia niezależności. Dodatkowo: odsetek czarnych subpikseli udziału w obszarze białym i czarnym sekretu oraz korelacja rozmytego udziału z sekretem. Dla porównania ten sam test dla **nałożenia wszystkich udziałów** (tam zależność musi być).

| Schemat | Analizowane | Liczba wzorów | χ² | p | % czarnych (biały / czarny obszar) | korelacja |
|---|---|---:|---:|---:|---|---:|
| 1x2 | udział 1 | 2 | 0.6 | 0.431 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| 1x2 | udział 2 | 2 | 2.6 | 0.11 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| 1x2 | **wszystkie 2 (nałożenie)** | 3 | 33000.0 | 0 ✅ | 50.0 / 100.0 | +0.835 |
| 2x2 | udział 1 | 6 | 3.8 | 0.584 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| 2x2 | udział 2 | 6 | 1.2 | 0.945 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| 2x2 | **wszystkie 2 (nałożenie)** | 7 | 33000.0 | 0 ✅ | 50.0 / 100.0 | +0.835 |
| (3,3) | udział 1 | 6 | 3.8 | 0.584 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (3,3) | udział 2 | 6 | 5.4 | 0.373 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (3,3) | udział 3 | 6 | 2.2 | 0.823 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (3,3) | udziały 1+2 (razem) | 24 | 16.1 | 0.851 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (3,3) | udziały 1+3 (razem) | 24 | 15.5 | 0.874 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (3,3) | udziały 2+3 (razem) | 24 | 15.2 | 0.888 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (3,3) | **wszystkie 3 (nałożenie)** | 5 | 33000.0 | 0 ✅ | 75.0 / 100.0 | +0.838 |
| (4,4) | udział 1 | 70 | 59.1 | 0.797 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | udział 2 | 70 | 56.4 | 0.863 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | udział 3 | 70 | 68.1 | 0.507 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | udział 4 | 70 | 64.5 | 0.63 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | udziały 1+2+3 (razem) | 22584 | 22516.7 | 0.621 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | udziały 1+2+4 (razem) | 22556 | 22403.0 | 0.762 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | udziały 1+3+4 (razem) | 22595 | 22585.8 | 0.514 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | udziały 2+3+4 (razem) | 22593 | 22534.3 | 0.606 ✅ | 50.0 / 50.0 | 0 (gęstość stała) |
| (4,4) | **wszystkie 4 (nałożenie)** | 9 | 33000.0 | 0 ✅ | 87.5 / 100.0 | +0.832 |

![bezpieczenstwo](T6_bezpieczenstwo.png)

Dwa podziały tego samego obrazu (bez ziarna) – udziały 1 różnią się w 50.0% subpikseli ✅; udział 1 z podziału A + udział 2 z podziału B daje po redukcji zgodność z sekretem tylko 73.2% – tyle, ile dałby obraz niezależny od sekretu (73.0%) ✅.

## T7. Kontrast i rozszerzenie pikseli (współczynnik ekspansji m)

Kontrast α = (h − l)/m, gdzie h, l – liczba czarnych subpikseli po nałożeniu dla piksela czarnego i białego.

| Schemat | n | blok | m | rozmiar udziału (sekret 300×110) | l (biały) | h (czarny) | α | zniekształcenie |
|---|---:|---|---:|---|---:|---:|---:|---|
| 1x2 | 2 | 1×2 | 2 | 600×110 | 1 | 2 | 0.500 | 2× poziomo |
| 2x2 | 2 | 2×2 | 4 | 600×220 | 2 | 4 | 0.500 | brak |
| nxn | 3 | 2×2 | 4 | 600×220 | 3 | 4 | 0.250 | brak |
| nxn | 4 | 2×4 | 8 | 1200×220 | 7 | 8 | 0.125 | 2× poziomo |
| nxn | 5 | 4×4 | 16 | 1200×440 | 15 | 16 | 0.062 | brak |
| nxn | 6 | 4×8 | 32 | 2400×440 | 31 | 32 | 0.031 | 2× poziomo |

## T8. Obsługa błędów (interfejs wiersza poleceń)

| Polecenie | Kod | Komunikat |
|---|---:|---|
| `podziel nie_ma_takiego.png` | 1 ✅ | BŁĄD: Plik nie istnieje: nie_ma_takiego.png |
| `podziel _uszkodzony.png` | 1 ✅ | BŁĄD: Nie można odczytać obrazu '_uszkodzony.png' (UnidentifiedImageError). Obsługiwane formaty: PNG, BMP, GIF, JPG, TIFF, PBM/PGM/PPM. |
| `podziel L.png -s nxn -n 12` | 1 ✅ | BŁĄD: Liczba udziałów n musi być liczbą całkowitą z zakresu 2..8. |
| `podziel L.png -b staly -p 300` | 1 ✅ | BŁĄD: Próg binaryzacji musi być z zakresu 0..255. |
| `zloz T2_1x2_udzial1.png` | 1 ✅ | BŁĄD: Do złożenia potrzebne są co najmniej 2 udziały. |
| `zloz T2_1x2_udzial1.png _maly_udzial.png` | 1 ✅ | BŁĄD: Udział nr 2 ma rozmiar 5×5, a udział nr 1 600×110 – udziały nie pasują do siebie. |
| `zloz T2_1x2_udzial1.png T3_2x2_udzial1.png --redukcja` | 1 ✅ | BŁĄD: Udział nr 2 ma rozmiar 600×220, a udział nr 1 600×110 – udziały nie pasują do siebie. |

Poprawne wywołania (katalog `wyniki/cli/`):

```
> python aplikacja.py podziel obrazy/sekret_tekst.png -s 2x2 -o wyniki/cli --folie
Sekret 300×110, schemat 2x2: n=2 udziały, piksel → blok 2×2 (4 subpiksele); udział 600×220.
  zapisano: wyniki\cli\sekret_tekst_sekret_binarny.png
  zapisano: wyniki\cli\sekret_tekst_2x2_udzial1.png
  zapisano: wyniki\cli\sekret_tekst_2x2_udzial1_folia.png
  zapisano: wyniki\cli\sekret_tekst_2x2_udzial2.png
  zapisano: wyniki\cli\sekret_tekst_2x2_udzial2_folia.png
  zapisano: wyniki\cli\sekret_tekst_2x2_nalozenie.png
  zapisano: wyniki\cli\sekret_tekst_2x2_nalozenie_redukcja.png
> python aplikacja.py zloz wyniki/cli/sekret_tekst_2x2_udzial1_folia.png wyniki/cli/sekret_tekst_2x2_udzial2.png -o wyniki/cli/zlozone_cli.png --redukcja
Rozpoznano schemat 2x2: n=2 udziały, piksel → blok 2×2 (4 subpiksele)
Złożono 2 udziały → wyniki\cli\zlozone_cli.png (300×110)
```

Złożenie folii z udziałem PNG + redukcja = sekret: ✅

## T9. Wydajność (obraz losowy 1000×1000, najlepszy z 3 pomiarów)

| Schemat | podział [s] | nałożenie + redukcja [s] | rozmiar udziału |
|---|---:|---:|---|
| 1x2 | 0.108 | 0.012 | 2000×1000 |
| 2x2 | 0.162 | 0.020 | 2000×2000 |
| (3,3) | 0.193 | 0.019 | 2000×2000 |
| (4,4) | 0.313 | 0.024 | 4000×2000 |

## Podsumowanie

Wszystkie sprawdzenia zaliczone ✅
