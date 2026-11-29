# Wyniki testów – StegoLab (LSB i patchwork)


Wygenerowano automatycznie skryptem `testy.py`. Dane testowe: katalog `dane_testowe/`.

| plik | wymiary | tryb | rozmiar [B] |
|---|---|---|---|
| scena.bmp | 512×512 | RGB | 786486 |
| gradient.bmp | 512×512 | RGB | 786486 |
| szum.bmp | 512×512 | RGB | 786486 |
| maly.bmp | 32×32 | RGB | 3126 |
| szary.bmp | 512×512 | L | 263222 |
| wiadomosc.txt | - | - | 117 |
| losowe.bin | - | - | 20000 |

## 1. Poprawność: osadzenie → zapis do pliku → odczyt

Dla każdego nośnika i zestawu parametrów osadzono losową wiadomość zajmującą ok. 90% pojemności, zapisano obraz do pliku BMP, wczytano ponownie i odczytano. Kolumna *zgodność* – porównanie bajt po bajcie z oryginałem (oraz SHA-256).

| nośnik | tryb | parametry | pojemność [B] | osadzono [B] | PSNR [dB] | czas [ms] | zgodność |
|---|---|---|---|---|---|---|---|
| scena.bmp | RGB | bity [0], kanały RGB, poziomo, sekwencyjnie, jawne | 98269 | 88442 | 51.60 | 41 | OK |
| scena.bmp | RGB | bity [0], kanały RGB, pionowo, sekwencyjnie, jawne | 98269 | 88442 | 51.60 | 38 | OK |
| scena.bmp | RGB | bity [0], kanały B, poziomo, sekwencyjnie, jawne | 32755 | 29479 | 56.36 | 17 | OK |
| scena.bmp | RGB | bity [0, 1], kanały RGB, poziomo, losowo, jawne | 196541 | 176886 | 44.60 | 94 | OK |
| scena.bmp | RGB | bity [0, 1, 2], kanały RGB, poziomo, sekwencyjnie, szyfrowane AES-GCM | 294785 | 265306 | 38.37 | 268 | OK |
| scena.bmp | RGB | bity [0, 1, 2, 3], kanały RGB, pionowo, losowo, szyfrowane AES-GCM | 393057 | 353751 | 32.24 | 275 | OK |
| scena.bmp | RGB | bity [2], kanały RG, poziomo, sekwencyjnie, jawne | 65512 | 58960 | 41.32 | 29 | OK |
| scena.bmp | RGB | bity [7], kanały RGB, poziomo, sekwencyjnie, jawne | 98269 | 88442 | 9.45 | 34 | OK |
| gradient.bmp | RGB | bity [0], kanały RGB, poziomo, sekwencyjnie, jawne | 98269 | 88442 | 51.60 | 34 | OK |
| gradient.bmp | RGB | bity [0], kanały RGB, pionowo, sekwencyjnie, jawne | 98269 | 88442 | 51.60 | 36 | OK |
| gradient.bmp | RGB | bity [0], kanały B, poziomo, sekwencyjnie, jawne | 32755 | 29479 | 56.38 | 19 | OK |
| gradient.bmp | RGB | bity [0, 1], kanały RGB, poziomo, losowo, jawne | 196541 | 176886 | 44.62 | 94 | OK |
| gradient.bmp | RGB | bity [0, 1, 2], kanały RGB, poziomo, sekwencyjnie, szyfrowane AES-GCM | 294785 | 265306 | 38.38 | 236 | OK |
| gradient.bmp | RGB | bity [0, 1, 2, 3], kanały RGB, pionowo, losowo, szyfrowane AES-GCM | 393057 | 353751 | 32.30 | 274 | OK |
| gradient.bmp | RGB | bity [2], kanały RG, poziomo, sekwencyjnie, jawne | 65512 | 58960 | 41.32 | 30 | OK |
| gradient.bmp | RGB | bity [7], kanały RGB, poziomo, sekwencyjnie, jawne | 98269 | 88442 | 9.46 | 33 | OK |
| szum.bmp | RGB | bity [0], kanały RGB, poziomo, sekwencyjnie, jawne | 98269 | 88442 | 51.60 | 33 | OK |
| szum.bmp | RGB | bity [0], kanały RGB, pionowo, sekwencyjnie, jawne | 98269 | 88442 | 51.59 | 36 | OK |
| szum.bmp | RGB | bity [0], kanały B, poziomo, sekwencyjnie, jawne | 32755 | 29479 | 56.36 | 21 | OK |
| szum.bmp | RGB | bity [0, 1], kanały RGB, poziomo, losowo, jawne | 196541 | 176886 | 44.60 | 96 | OK |
| szum.bmp | RGB | bity [0, 1, 2], kanały RGB, poziomo, sekwencyjnie, szyfrowane AES-GCM | 294785 | 265306 | 38.37 | 231 | OK |
| szum.bmp | RGB | bity [0, 1, 2, 3], kanały RGB, pionowo, losowo, szyfrowane AES-GCM | 393057 | 353751 | 32.31 | 277 | OK |
| szum.bmp | RGB | bity [2], kanały RG, poziomo, sekwencyjnie, jawne | 65512 | 58960 | 41.32 | 30 | OK |
| szum.bmp | RGB | bity [7], kanały RGB, poziomo, sekwencyjnie, jawne | 98269 | 88442 | 9.45 | 36 | OK |
| szary.bmp | L | bity [0], kanały RGB, poziomo, sekwencyjnie, jawne | 32734 | 29460 | 51.59 | 16 | OK |
| szary.bmp | L | bity [0], kanały RGB, pionowo, sekwencyjnie, jawne | 32734 | 29460 | 51.59 | 23 | OK |
| szary.bmp | L | bity [0], kanały B, poziomo, sekwencyjnie, jawne | 32734 | 29460 | 51.61 | 17 | OK |
| szary.bmp | L | bity [0, 1], kanały RGB, poziomo, losowo, jawne | 65470 | 58923 | 44.61 | 42 | OK |
| szary.bmp | L | bity [0, 1, 2], kanały RGB, poziomo, sekwencyjnie, szyfrowane AES-GCM | 98178 | 88360 | 38.40 | 174 | OK |
| szary.bmp | L | bity [0, 1, 2, 3], kanały RGB, pionowo, losowo, szyfrowane AES-GCM | 130914 | 117822 | 32.34 | 190 | OK |
| szary.bmp | L | bity [2], kanały RG, poziomo, sekwencyjnie, jawne | 32734 | 29460 | 39.58 | 15 | OK |
| szary.bmp | L | bity [7], kanały RGB, poziomo, sekwencyjnie, jawne | 32734 | 29460 | 9.45 | 16 | OK |
| maly.bmp | RGB | bity [0], kanały RGB, poziomo, sekwencyjnie, jawne | 349 | 314 | 51.59 | 9 | OK |
| maly.bmp | RGB | bity [0], kanały RGB, pionowo, sekwencyjnie, jawne | 349 | 314 | 51.57 | 11 | OK |
| maly.bmp | RGB | bity [0], kanały B, poziomo, sekwencyjnie, jawne | 115 | 103 | 55.60 | 7 | OK |
| maly.bmp | RGB | bity [0, 1], kanały RGB, poziomo, losowo, jawne | 701 | 630 | 44.85 | 8 | OK |
| maly.bmp | RGB | bity [0, 1, 2], kanały RGB, poziomo, sekwencyjnie, szyfrowane AES-GCM | 1025 | 922 | 38.61 | 137 | OK |
| maly.bmp | RGB | bity [0, 1, 2, 3], kanały RGB, pionowo, losowo, szyfrowane AES-GCM | 1377 | 1239 | 32.74 | 137 | OK |
| maly.bmp | RGB | bity [2], kanały RG, poziomo, sekwencyjnie, jawne | 232 | 208 | 41.70 | 10 | OK |
| maly.bmp | RGB | bity [7], kanały RGB, poziomo, sekwencyjnie, jawne | 349 | 314 | 9.89 | 9 | OK |

Uwagi: wszystkie nośniki i steganogramy są plikami BMP (24-bitowe RGB, `szary.bmp` – 8-bitowy w odcieniach szarości). Obraz szary ma jeden kanał L (parametr kanałów jest ignorowany).

## 2. Różne rodzaje wiadomości

| wiadomość | rozmiar [B] | typ / nazwa | SHA-256 odczytu (pocz.) | wynik |
|---|---|---|---|---|
| pusta wiadomość | 0 | (tekst) | e3b0c44298fc1c14 | OK |
| 1 znak | 1 | (tekst) | 559aead08264d579 | OK |
| tekst z polskimi znakami i emoji (plik wiadomosc.txt) | 117 | (tekst) | 22055bc321edb856 | OK |
| tekst zaszyfrowany + losowa kolejność | 117 | (tekst) | 22055bc321edb856 | OK |
| plik binarny losowe.bin (20 000 B) | 20000 | losowe.bin | e343ef8568862e7f | OK |
| plik PDF z poleceniem (98492 B), bity 0,1 | 98492 | Steganografia.pdf | 5eb7ff272f7c4c68 | OK |

Odczytany tekst (test 3):

```
Litwo! Ojczyzno moja! ty jesteś jak zdrowie.
Zażółć gęślą jaźń – ZAŻÓŁĆ GĘŚLĄ JAŹŃ. €ß😀
```

Steganogram z ukrytym plikiem PDF: `wyniki/obrazy/scena_z_pdf.bmp`, plik odczytany z obrazu: `wyniki/obrazy/odczytany_Steganografia.pdf` (identyczny z oryginałem).

## 3. Obsługa błędów i zabezpieczenia

| przypadek | reakcja programu | wynik |
|---|---|---|
| wiadomość równa pojemności (98269 B) | osadzono i odczytano | OK |
| wiadomość o 1 B za duża (98270 B) | odrzucono: *Wiadomość jest za duża: 98270 B, a pojemność obrazu przy wybranych parametrach wynosi 98269 B. Wybierz większy obraz, więcej bitów lub kanałów.* | OK |
| plik losowe.bin (20 000 B) w obrazie 32×32 | odrzucono: *Wiadomość jest za duża: 20000 B, a pojemność obrazu przy wybranych parametrach wynosi 339 B. Wybierz większy obraz, więcej bitów lub kanałów.* | OK |
| odczyt z obrazu bez wiadomości | odrzucono: *Obraz nie zawiera wiadomości ukrytej tym programem (brak znacznika STEG).* | OK |
| szyfrowanie bez hasła | odrzucono: *Szyfrowanie i kolejność losowa wymagają podania hasła.* | OK |
| odczyt zaszyfrowanej wiadomości bez hasła | odrzucono: *Wiadomość jest chroniona hasłem (szyfrowanie lub kolejność losowa) – podaj hasło.* | OK |
| odczyt zaszyfrowanej wiadomości złym hasłem | odrzucono: *Błędne hasło – nie udało się odszyfrować wiadomości (błąd uwierzytelnienia GCM).* | OK |
| kolejność losowa – złe hasło | odrzucono: *Błąd sumy kontrolnej CRC32 – błędne hasło lub obraz został zmodyfikowany.* | OK |
| modyfikacja 1 bitu obrazu (w obszarze danych) | odrzucono: *Błąd sumy kontrolnej CRC32 – obraz został zmodyfikowany (np. kompresja stratna).* | OK |
| zapis wyniku do pliku .png (format inny niż BMP) | odrzucono: *Nie można zapisać wyniku jako '.png'. Program zapisuje steganogramy wyłącznie w formacie BMP – podaj nazwę pliku z rozszerzeniem .bmp.* | OK |
| zapis wyniku do pliku .jpg (format inny niż BMP) | odrzucono: *Nie można zapisać wyniku jako '.jpg'. Program zapisuje steganogramy wyłącznie w formacie BMP – podaj nazwę pliku z rozszerzeniem .bmp.* | OK |
| zapis wyniku do pliku .tif (format inny niż BMP) | odrzucono: *Nie można zapisać wyniku jako '.tif'. Program zapisuje steganogramy wyłącznie w formacie BMP – podaj nazwę pliku z rozszerzeniem .bmp.* | OK |
| nośnik w formacie PNG (plik .png) | odrzucono: *Plik wyniki\obrazy\_obcy.png ma rozszerzenie '.png'. Program obsługuje wyłącznie pliki BMP (*.bmp) – przekonwertuj obraz do BMP (np. w programie Paint: Zapisz jako → BMP).* | OK |
| nośnik w formacie JPEG (plik .jpg) | odrzucono: *Plik wyniki\obrazy\_obcy.jpg ma rozszerzenie '.jpg'. Program obsługuje wyłącznie pliki BMP (*.bmp) – przekonwertuj obraz do BMP (np. w programie Paint: Zapisz jako → BMP).* | OK |
| nośnik w formacie GIF (plik .gif) | odrzucono: *Plik wyniki\obrazy\_obcy.gif ma rozszerzenie '.gif'. Program obsługuje wyłącznie pliki BMP (*.bmp) – przekonwertuj obraz do BMP (np. w programie Paint: Zapisz jako → BMP).* | OK |
| plik PNG z fałszywym rozszerzeniem .bmp | odrzucono: *Plik wyniki\obrazy\_obcy.bmp jest w formacie PNG, a nie BMP. Program obsługuje wyłącznie pliki BMP (*.bmp) – przekonwertuj obraz do BMP (np. w programie Paint: Zapisz jako → BMP).* | OK |
| BMP 8-bitowy z paletą kolorów (tryb P) | odrzucono: *Obraz wyniki\obrazy\_obcy.bmp ma nieobsługiwany tryb P. Użyj pliku BMP 24-bitowego (RGB) lub 8-bitowego w odcieniach szarości.* | OK |
| steganogram po kompresji JPEG (q=95) | odrzucono: *Obraz nie zawiera wiadomości ukrytej tym programem (brak znacznika STEG).* | OK |
| nieistniejący plik nośnika | odrzucono: *Nie znaleziono pliku: dane_testowe\brak.bmp* | OK |
| niepoprawny numer bitu (8) | odrzucono: *Numer bitu musi być z zakresu 0..7.* | OK |

## 4. Jakość steganogramu (zniekształcenia)

Obraz `scena.bmp` 512×512, wiadomość losowa wypełniająca **100%** pojemności, kanały RGB. MSE – błąd średniokwadratowy, PSNR = 10·log10(255²/MSE); PSNR > 40 dB uznaje się za zmianę niezauważalną.

| bity | pojemność [B] | [KiB] | MSE | PSNR [dB] | maks. zmiana | zmienione wartości |
|---|---|---|---|---|---|---|
| 0 | 98269 | 96.0 | 0.50 | 51.14 | 1 | 50.0% |
| 0..1 | 196541 | 191.9 | 2.51 | 44.14 | 3 | 75.0% |
| 0..2 | 294813 | 287.9 | 10.51 | 37.92 | 7 | 87.5% |
| 0..3 | 393085 | 383.9 | 43.01 | 31.79 | 15 | 93.8% |
| 0..4 | 491356 | 479.8 | 186.69 | 25.42 | 31 | 96.9% |
| 0..5 | 589628 | 575.8 | 519.67 | 20.97 | 63 | 98.4% |
| 0..6 | 687900 | 671.8 | 2761.28 | 13.72 | 127 | 99.2% |
| 0..7 | 786172 | 767.7 | 8710.02 | 8.73 | 255 | 99.6% |

Tylko jeden bit, ale wyższy (pełna pojemność 98 KiB):

| bit | PSNR [dB] |
|---|---|
| 0 | 51.15 |
| 1 | 45.13 |
| 2 | 39.10 |
| 3 | 33.08 |
| 4 | 27.07 |
| 5 | 21.05 |
| 6 | 15.02 |
| 7 | 9.00 |

![PSNR](psnr_bity.png)

![porównanie](porownanie_obrazow.png)

Wycinek 64×64 w powiększeniu (oryginał / 1 LSB / 4 LSB):

![powiększenie](powiekszenie.png)

## 5. Sposób umieszczania wiadomości (płaszczyzna bitu 0, kanał R)

Wiadomość zajmuje 30% pojemności. Biały/czarny = wartość bitu 0. W kolejności sekwencyjnej widać obszar z „szumem” wiadomości (u góry przy zapisie poziomym, z lewej przy pionowym); po zaszyfrowaniu bity wiadomości są nieodróżnialne od losowych, a przy kolejności pseudolosowej są rozproszone po całym obrazie. W lewym górnym rogu (pierwsze 86 pikseli wiersza 0) zawsze znajduje się nagłówek.

![płaszczyzna](plaszczyzna_bitowa.png)

## 6. Steganaliza – atak chi-kwadrat

Zapis do LSB wyrównuje liczności par wartości (2i, 2i+1) w histogramie. Test χ² (Westfeld–Pfitzmann) liczony dla coraz większej części obrazu (wierszami) daje prawdopodobieństwo osadzenia p ≈ 1 w obszarze z wiadomością, a p ≈ 0 dla czystego obrazu. Nośnik: `scena.bmp`.

| obraz | p (25% obrazu) | p (50%) | p (100%) |
|---|---|---|---|
| czysty nośnik | 0.000 | 0.000 | 0.000 |
| 50% sekwencyjnie | 0.995 | 1.000 | 0.000 |
| 50% losowo | 0.000 | 0.000 | 0.000 |
| 100% | 1.000 | 1.000 | 1.000 |

![chi2](atak_chi2.png)

## 7. Algorytm patchwork

Obraz `scena.bmp`, klucz tekstowy, identyfikator 4 B (`PUT!`) = 32 bity + 1 grupa obecności, 33 grupy × k par pikseli.

| δ | PSNR [dB] | k par/grupę | S = śr(a−b) | z | wykryto | odczytany ID | test |
|---|---|---|---|---|---|---|---|
| 1 | 48.14 | 3971 | 2.40 | 2.9 | nie | PUT! | — |
| 2 | 42.12 | 3971 | 4.40 | 5.3 | tak | PUT! | OK |
| 3 | 38.60 | 3971 | 6.39 | 7.7 | tak | PUT! | OK |
| 5 | 34.16 | 3971 | 10.38 | 12.5 | tak | PUT! | OK |

### Odporność na ataki (δ = 3) w porównaniu z LSB


| atak | z (ze znakiem) | wykryto | z (obraz bez znaku) | odczytany ID | BER ID | wiadomość LSB |
|---|---|---|---|---|---|---|
| bez ataku | 7.7 | tak | 0.5 | PUT! | 0% | OK |
| JPEG q=90 | 5.6 | tak | 0.5 | PUT! | 0% | zniszczona |
| JPEG q=75 | 3.3 | nie | 0.5 | PUT! | 0% | zniszczona |
| JPEG q=50 | 1.9 | nie | 0.4 | PU! | 3% | zniszczona |
| JPEG q=30 | 1.1 | nie | 0.3 | P% | 12% | zniszczona |
| szum gaussowski σ=5 | 7.5 | tak | 0.3 | PUT! | 0% | zniszczona |

Fałszywe alarmy (z > 4) dla 600 prób bez znaku lub ze złym kluczem: **0**; zakres z: -2.96 … 3.29.

![patchwork](patchwork_z.png)

## 8. Test aplikacji (wiersz poleceń)

```
> python aplikacja.py pojemnosc dane_testowe/scena.bmp --bity 0,1
Obraz: 512×512 px, tryb RGB, rozmiar pliku 786486 B
Parametry: bity [0, 1], kanały RGB, poziomo, sekwencyjnie, jawne
Pojemność: 1572348 bitów → maks. 196541 B tekstu (191.9 KiB)

> python aplikacja.py ukryj dane_testowe/scena.bmp wyniki/obrazy/cli_scena_stego.bmp --plik dane_testowe/wiadomosc.txt --bity 0 --losowo --szyfruj --haslo Tajne-Haslo-2026
Zapisano wyniki/obrazy/cli_scena_stego.bmp: ukryto 117 B z 98228 B możliwych (0.1% pojemności), PSNR = 78.43 dB
Weryfikacja odczytu: OK

> python aplikacja.py odczytaj wyniki/obrazy/cli_scena_stego.bmp --haslo Tajne-Haslo-2026 --zapisz wyniki/obrazy/cli_odczyt.txt
Parametry: bity [0], kanały RGB, poziomo, losowo, szyfrowane AES-GCM
Ukryty plik 'wiadomosc.txt' (117 B) zapisano jako wyniki/obrazy/cli_odczyt.txt

> python aplikacja.py odczytaj wyniki/obrazy/cli_scena_stego.bmp --haslo zle
Błąd: Błąd sumy kontrolnej CRC32 – błędne hasło lub obraz został zmodyfikowany.

> python aplikacja.py pw-oznacz dane_testowe/scena.bmp wyniki/obrazy/cli_pw.bmp --klucz K --id PUT!
Zapisano wyniki/obrazy/cli_pw.bmp: PSNR = 38.60 dB, par na bit = 3971, z = 6.0; długość identyfikatora do detekcji: 4 B

> python aplikacja.py pw-wykryj wyniki/obrazy/cli_pw.bmp --klucz K --dl-id 4
S = 5.013, z = 6.05 (próg 4.0) → ZNAK WODNY OBECNY
Identyfikator: 'PUT!'

> python aplikacja.py pw-wykryj dane_testowe/scena.bmp --klucz K
S = -0.556, z = -0.75 (próg 4.0) → brak znaku wodnego

> python aplikacja.py ukryj wyniki/psnr_bity.png wyniki/obrazy/x.bmp --tekst test
Błąd: Plik wyniki/psnr_bity.png ma rozszerzenie '.png'. Program obsługuje wyłącznie pliki BMP (*.bmp) – przekonwertuj obraz do BMP (np. w programie Paint: Zapisz jako → BMP).

> python aplikacja.py ukryj dane_testowe/scena.bmp wyniki/obrazy/x.png --tekst test
Błąd: Nie można zapisać wyniku jako '.png'. Program zapisuje steganogramy wyłącznie w formacie BMP – podaj nazwę pliku z rozszerzeniem .bmp.

```
Plik odczytany przez aplikację jest identyczny z `wiadomosc.txt`: OK

## Podsumowanie


Liczba niepowodzeń: **0**
