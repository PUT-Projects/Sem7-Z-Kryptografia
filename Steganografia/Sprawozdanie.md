# Steganografia – sprawozdanie

**Cel ćwiczenia:** praktyczne wykorzystanie ukrywania informacji w plikach graficznych,
implementacja wybranego algorytmu.

Polecenie wymaga jednego algorytmu – **LSB** (lub jego modyfikacji) albo **patchwork** – i dopuszcza
oba. Zaimplementowano oba: LSB jako główny algorytm do ukrywania wiadomości oraz patchwork (znak wodny).
Aplikacja nosi nazwę **StegoLab 1.0**. Nośnikiem i steganogramem są wyłącznie pliki **BMP**.
Elementy oznaczone jako *(dodatek)* nie są wymagane przez polecenie – przy każdym podano, czym jest
i do czego służy.

## 1. Pliki (zad. 8 – załączniki)

| Plik | Zawartość |
|---|---|
| `stego.py` | biblioteka: LSB, patchwork, nagłówek, szyfrowanie, generator permutacji, miary MSE/PSNR |
| `aplikacja.py` | aplikacja dla użytkownika: menu interaktywne (INFO, pomoc) i tryb wiersza poleceń |
| `testy.py` | przygotowanie danych testowych, wszystkie testy, wykresy, raport `wyniki/testy.md` |
| `dane_testowe/` | obrazy testowe BMP (scena, gradient, szum, odcienie szarości, 32×32) i wiadomości |
| `wyniki/testy.md` | pełny raport z testów (generowany automatycznie) |
| `wyniki/*.png` | wykresy i ilustracje do sprawozdania (rysunki matplotlib, nie nośniki) |
| `wyniki/obrazy/` | przykładowe steganogramy BMP (m.in. `scena_z_pdf.bmp` z ukrytym plikiem PDF polecenia) |

Uruchomienie:

```
python -m pip install pillow numpy cryptography matplotlib scipy   # scipy i matplotlib tylko dla testy.py
python aplikacja.py               # menu interaktywne
python aplikacja.py --help        # tryb wiersza poleceń
python testy.py                   # testy + raport wyniki/testy.md
```

Program wykonywalny (opcjonalnie): `python -m pip install pyinstaller` i `pyinstaller --onefile aplikacja.py`
(plik `dist/aplikacja.exe`).

## 2. Opis algorytmów (zad. 2)

### 2.1. LSB – metoda najmniej znaczącego bitu

Piksel obrazu RGB to trzy składowe po 8 bitów (0..255). Zmiana bitu nr 0 (najmłodszego) zmienia
wartość składowej najwyżej o 1 (0,4% zakresu) – oko tego nie zauważa. Bity wiadomości zapisuje się
kolejno w najmłodszych bitach kolejnych składowych kolejnych pikseli: `v' = (v & ~1) | bit`.
Odczyt: `bit = v & 1`. Pojemność obrazu W×H: `W·H·3` bity, czyli ok. 1/8 rozmiaru bitmapy
(512×512 RGB → 96 KiB).

**Zaimplementowane modyfikacje:**

- **Modyfikacja różnych bitów** (przykład z polecenia) – użytkownik wybiera dowolny podzbiór bitów 0..7,
  np. `0` (klasyczny LSB), `0,1` (podwójna pojemność) lub `2`. Zapis bitu k:
  `v' = (v & ~(1<<k)) | (bit<<k)`; wartość zmienia się najwyżej o 2^k.
- **Kierunek zapisu** (wymagany w specyfikacji) – poziomy (wierszami) lub pionowy (kolumnami).
- *(dodatek)* **Wybór kanałów R, G, B** – np. tylko B, na który oko jest najmniej czułe; zmniejsza
  zniekształcenie kosztem pojemności.
- *(dodatek)* **Kolejność pseudolosowa** – piksele odwiedzane w kolejności zależnej od hasła; zmiany są
  rozproszone po całym obrazie, co utrudnia wykrycie (p. 6.5).
- *(dodatek, polecenie wymaga co najmniej wiadomości jawnej)* **Szyfrowanie** wiadomości przed osadzeniem.

**Algorytmy pomocnicze:**

- **Generator pseudolosowy** (kolejność losowa i patchwork): PCG64 z numpy, ziarno
  `SHA-256(etykieta ‖ sól ‖ hasło)`; to samo hasło i sól dają u nadawcy i odbiorcy tę samą permutację
  pikseli (Fisher–Yates), a losowa sól z nagłówka sprawia, że każde osadzenie jest inne.
- **Szyfrowanie**: AES-256-GCM, klucz z hasła przez PBKDF2-HMAC-SHA256 (200 000 iteracji). GCM daje
  poufność i integralność – złe hasło jest wykrywane.
- *(dodatek)* **CRC32** – suma kontrolna w nagłówku; służy do wykrycia uszkodzonego steganogramu
  (np. po kompresji JPEG) także dla wiadomości jawnej.

### 2.2. Patchwork

Algorytm Bendera, Gruhla i Morimoto (1996) – statystyczny znak wodny:

1. Z klucza (generator jak wyżej) wybiera się n par różnych pikseli (a_i, b_i).
2. Osadzanie: jasność wszystkich składowych pikseli a_i zwiększa się o δ, a pikseli b_i
   zmniejsza o δ (z obcięciem do 0..255).
3. Detekcja: `S = (1/n)·Σ(a_i − b_i)` liczone na jasności (średnia R, G, B). Dla obrazu bez znaku
   (lub złego klucza) piksele są losowe i E[S] = 0; dla oznaczonego E[S] ≈ 2δ.
   Statystyka `z = S / (σ_d / √n)` (σ_d – odchylenie standardowe różnic) ma dla obrazu bez znaku
   rozkład ≈ N(0, 1). Znak jest obecny, gdy **z > 4** (prawdopodobieństwo fałszywego alarmu ≈ 3·10⁻⁵).

*(dodatek)* **Identyfikator wielobitowy** – klasyczny patchwork odpowiada tylko „znak jest / nie ma”.
Tu pary dzieli się na grupy: grupa 0 oznacza obecność znaku, a każda następna koduje 1 bit krótkiego
identyfikatora (znak +δ/−δ). Patchwork przenosi więc kilka bajtów, ale jest odporny na przetwarzanie
obrazu – służy do znakowania (ochrony praw autorskich), a nie do ukrytej komunikacji.

## 3. Specyfikacja założeń (zad. 3)

| Założenie | Realizacja |
|---|---|
| **Dane wejściowe – nośnik** | wyłącznie plik **BMP**: 24-bitowy (RGB) lub 8-bitowy w odcieniach szarości (L). Inne formaty (PNG, JPEG, GIF, TIFF…) są odrzucane z komunikatem – program sprawdza rozszerzenie `.bmp` i rzeczywistą zawartość pliku (np. PNG przemianowany na `.bmp` też jest odrzucany). Odrzucane są również inne tryby BMP (np. 8-bitowa paleta kolorów); program niczego nie konwertuje – obraz trzeba wcześniej zapisać jako BMP (np. w Paincie). Rozmiar dowolny (ograniczony pamięcią; testowano do 512×512, obraz 4000×3000 to ok. 4,5 MB pojemności przy 1 bicie). |
| **Dane wejściowe – wiadomość** | tekst z **klawiatury** (UTF-8, polskie znaki, emoji, wiele linii) lub dowolny **plik** (binarny; zapisywana jest też jego nazwa). Parametry i hasło – z klawiatury (hasło bez echa) lub argumentów wiersza poleceń. |
| **Dane wyjściowe** | steganogram zapisywany wyłącznie do pliku **BMP** (format bezstratny, bez kompresji); nazwa wyniku z innym rozszerzeniem (`.png`, `.jpg`, `.tif`…) jest odrzucana. Odczytana wiadomość: tekst **na ekran** i do pliku **na życzenie** użytkownika; ukryty plik – do pliku (domyślnie pod oryginalną nazwą). Na ekranie: pojemność, wykorzystanie, PSNR, wynik weryfikacji. |
| **Rozmiar danych** | maks. `⌊(W·H − P_nagł)·kanały·bity / 8⌋ − 2 − |nazwa| (− 28 przy szyfrowaniu)` bajtów, gdzie P_nagł = 86 pikseli RGB (256 pikseli w obrazie szarym). Długość zapisana na 32 bitach (do 4 GiB). Przykład 512×512 RGB: 1 bit – 98 269 B, 2 bity – 196 541 B, 4 bity – 393 085 B. |
| **Format danych** | nagłówek 32 B + dane: `typ(1) ‖ dł. nazwy(1) ‖ nazwa ‖ treść`; przy szyfrowaniu `nonce(12) ‖ AES-GCM(dane) ‖ tag(16)`. Bajty zapisywane od najstarszego bitu (MSB first). |
| **Miejsce w pliku-nośniku** | nagłówek zawsze w bicie 0 kanałów R, G, B pierwszych 86 pikseli (wiersz 0, od lewej), dane – w wybranych bitach/kanałach pozostałych pikseli; kolejność: piksel → kanał → bit. |
| **Kierunek zapisu** | poziomy (wierszami) lub pionowy (kolumnami) albo pseudolosowy (permutacja z hasła). |
| **Początek / koniec / długość / istnienie** | początek – stała pozycja nagłówka; **istnienie** – znacznik `STEG` + wersja formatu; **długość** – pole 32-bit (koniec wiadomości); poprawność – CRC32. Parametry osadzania (bity, kanały, kierunek, flagi) zapisane w nagłówku, więc odbiorca podaje tylko obraz i ewentualnie hasło. |
| **Zabezpieczenie przed zbyt dużą wiadomością** | przed modyfikacją obrazu porównywany jest rozmiar wiadomości z pojemnością; zbyt duża jest odrzucana z komunikatem o pojemności (test: pojemność 98 269 B – przyjęta, 98 270 B – odrzucona). Pojemność można sprawdzić wcześniej (opcja menu 3). |
| **Wiadomość jawna / zaszyfrowana** | obie opcje: jawna (domyślnie) lub zaszyfrowana AES-256-GCM. |
| **Ograniczenia** | steganogram LSB nie przetrwa kompresji stratnej, skalowania, obrotu, kadrowania ani zmiany jasności (wykrywane przez CRC32); obsługiwany jest tylko format BMP (24-bit RGB lub 8-bit szary); nagłówek jawny ujawnia istnienie wiadomości osobie znającej format (zawartość chroni szyfrowanie); patchwork wymaga znajomości klucza i długości identyfikatora, a obraz musi mieć co najmniej 2·10·grup pikseli. |
| **Środowisko** | język Python 3.13; biblioteki Pillow 13 (odczyt/zapis plików BMP), numpy 2 (operacje na bitach), cryptography 46 (AES-GCM); do testów matplotlib i scipy. Wykonanie: Windows 11 (kod przenośny – Linux, macOS). |

## 4. Interfejs (zad. 4)

`python aplikacja.py` uruchamia menu tekstowe:

```
=== StegoLab 1.0 – steganografia w obrazach (LSB, patchwork) ===
Autor: Mateusz Chlebosz

MENU  1 INFO (opis algorytmów)  2 Pomoc  3 Pojemność obrazu
      4 Ukryj wiadomość (LSB)    5 Odczytaj wiadomość (LSB)
      6 Patchwork: oznacz obraz  7 Patchwork: wykryj znak   0 Koniec
```

- **INFO** – nazwa, wersja, autor, środowisko, opis obu algorytmów i ich modyfikacji, formaty danych (tylko BMP).
- **Pomoc** – instrukcja krok po kroku i uwagi (tylko pliki BMP, nie konwertować steganogramu do JPEG, kompromis pojemność/jakość).
- Domyślne nazwy wyników to `<nośnik>_stego.bmp` i `<nośnik>_pw.bmp`.
- Każde pytanie ma wartość domyślną w nawiasie `[ ]` (Enter = akceptacja); hasło wpisywane bez echa.
- Przed osadzeniem wyświetlana jest pojemność, po osadzeniu – wykorzystanie pojemności, PSNR
  i wynik automatycznej **weryfikacji** (ponowny odczyt zapisanego pliku).
- Przy odczycie program najpierw pokazuje parametry z nagłówka i pyta o hasło tylko gdy jest potrzebne.
- Błędy (brak pliku, format inny niż BMP, za duża wiadomość, złe hasło, brak wiadomości…) są opisywane po polsku
  i nie przerywają programu.

*(dodatek)* Tryb wiersza poleceń (do skryptów i testów automatycznych): `info`, `pojemnosc`, `ukryj`, `odczytaj`, `pw-oznacz`,
`pw-wykryj` (przykłady w `wyniki/testy.md`, p. 8).

## 5. Implementacja (zad. 5)

Funkcja `load_image` przyjmuje tylko plik BMP w trybie RGB lub L (inaczej zgłasza `StegoError`), a
`save_image` zapisuje tylko do `.bmp`. Obraz jest wczytywany do tablicy numpy `uint8` o kształcie (H, W, C) i spłaszczany. Dla zadanych
parametrów wyznaczana jest tablica **pozycji** kolejnych bitów wiadomości: (indeks wartości,
numer bitu). Indeks wartości = `p·C + kanał`, gdzie p to numer piksela w kolejności zapisu:

```python
idx = np.arange(H * W).reshape(H, W)
order = idx.T.ravel() if vertical else idx.ravel()     # kierunek
order = order[order >= header_pixels]                   # piksele nagłówka zarezerwowane
if random_order:
    order = rng(password, salt).permutation(order)      # kolejność pseudolosowa
```

Zapis i odczyt bitów są wektorowe (bez pętli po pikselach), osobno dla każdej płaszczyzny bitowej:

```python
flat[idx] = (flat[idx] & ~(1 << k)) | (bits << k)       # zapis
bits = (flat[idx] >> k) & 1                              # odczyt
```

Osadzenie 96 KiB w obrazie 512×512 trwa ok. 35–40 ms (z zapisem i odczytem pliku BMP),
z szyfrowaniem ok. 0,25–0,3 s (koszt PBKDF2). Patchwork – funkcje `patchwork_embed` /
`patchwork_detect` w `stego.py` (operacje na tablicy indeksów par, kształt (grupy, k)).

## 6. Testy i wyniki (zad. 6)

Dane testowe generuje `testy.py` (katalog `dane_testowe/`, wszystkie obrazy w formacie BMP):
syntetyczna „scena” 512×512 z szumem sensora (zastępuje fotografię) `scena.bmp`, gradient
`gradient.bmp`, szum losowy `szum.bmp`, wersja szara 8-bitowa `szary.bmp` (L) oraz mały obraz 32×32
`maly.bmp`; wiadomości: tekst z polskimi znakami i emoji
`wiadomosc.txt`, plik binarny 20 000 B oraz plik PDF z poleceniem do ćwiczenia (98 492 B).
Pełne wyniki: **`wyniki/testy.md`**. Wszystkie testy zakończyły się zgodnie z oczekiwaniami
(**0 niepowodzeń**).

### 6.1. Poprawność odczytu

Dla 5 nośników BMP × 8 zestawów parametrów (1, 2, 3, 4 bity, bit 2, bit 7; kanały RGB/B/RG; poziomo
i pionowo; sekwencyjnie i losowo; jawnie i z szyfrowaniem) osadzono losową wiadomość zajmującą 90%
pojemności, zapisano plik, wczytano go i odczytano: **we wszystkich 40 przypadkach odczytana
wiadomość jest identyczna bit w bit** (porównanie bajtów i SHA-256). Poprawnie odczytano też
wiadomość pustą, 1-znakową, tekst UTF-8 z emoji, plik binarny i plik PDF (98 492 B, bity 0,1) –
odzyskany PDF (`wyniki/obrazy/odczytany_Steganografia.pdf`, steganogram `wyniki/obrazy/scena_z_pdf.bmp`)
jest identyczny z oryginałem.

Odczytany tekst:

```
Litwo! Ojczyzno moja! ty jesteś jak zdrowie.
Zażółć gęślą jaźń – ZAŻÓŁĆ GĘŚLĄ JAŹŃ. €ß😀
```

### 6.2. Obsługa błędów

| Przypadek | Reakcja |
|---|---|
| wiadomość = pojemność (98 269 B) | osadzona i odczytana poprawnie |
| wiadomość o 1 B za duża / plik 20 kB w obrazie 32×32 (pojemność 339 B) | odrzucona z podaniem pojemności |
| obraz bez wiadomości | „brak znacznika STEG” |
| szyfrowanie bez hasła / odczyt bez hasła | odrzucone – wymagane hasło |
| złe hasło (szyfrowanie) | błąd uwierzytelnienia GCM |
| złe hasło (kolejność losowa) | błąd CRC32 |
| zmiana 1 bitu w obszarze danych | błąd CRC32 |
| steganogram po kompresji JPEG q=95 (atak na obraz w pamięci) | zniszczony nagłówek – brak wiadomości |
| zapis wyniku do `.png` / `.jpg` / `.tif` | odrzucony – wynik tylko jako `.bmp` |
| nośnik PNG / JPEG / GIF | odrzucony – obsługiwany tylko format BMP |
| plik PNG z fałszywym rozszerzeniem `.bmp` | odrzucony – rozpoznany format PNG, a nie BMP |
| BMP 8-bitowy z paletą kolorów (tryb P) | odrzucony – nieobsługiwany tryb (tylko RGB lub L) |
| nieistniejący plik nośnika | „Nie znaleziono pliku” |
| niepoprawny numer bitu (8) | odrzucony – zakres 0..7 |

### 6.3. Jakość steganogramu

Scena 512×512, wiadomość wypełniająca 100% pojemności:

| bity | pojemność | MSE | PSNR [dB] | maks. zmiana | zmienione wartości |
|---|---|---|---|---|---|
| 0 | 96 KiB | 0,50 | 51,1 | 1 | 50,0% |
| 0..1 | 192 KiB | 2,51 | 44,1 | 3 | 75,0% |
| 0..2 | 288 KiB | 10,5 | 37,9 | 7 | 87,5% |
| 0..3 | 384 KiB | 43,0 | 31,8 | 15 | 93,8% |
| 0..7 | 768 KiB | 8710 | 8,7 | 255 | 99,6% |

Tylko jeden bit k (stała pojemność 96 KiB): PSNR = 51,1 / 45,1 / 39,1 / 33,1 / … / 9,0 dB dla
k = 0, 1, 2, 3, …, 7 – każdy wyższy bit to spadek o ~6 dB (dwukrotnie większa zmiana amplitudy).

![PSNR](wyniki/psnr_bity.png)

![porównanie](wyniki/porownanie_obrazow.png)

Przy 1–2 bitach obraz jest wizualnie nieodróżnialny od oryginału (PSNR > 44 dB). Przy 4 bitach
(PSNR 32 dB) w gładkich obszarach (niebo) widać ziarno szumu (`wyniki/powiekszenie.png`).
Wiadomość osadzona tylko w bicie 7 całkowicie niszczy obraz.

### 6.4. Rozmieszczenie wiadomości

Płaszczyzna bitu 0 (kanał R) gradientu z wiadomością zajmującą 30% pojemności – pokazuje, gdzie
fizycznie trafia wiadomość przy różnych kierunkach zapisu:

![płaszczyzna](wyniki/plaszczyzna_bitowa.png)

Przy zapisie sekwencyjnym obszar z wiadomością jest wyraźnie widoczny (górne 30% wierszy przy zapisie
poziomym, lewe 30% kolumn przy pionowym); przy kolejności pseudolosowej zmiany są rozproszone po całym
obrazie, a tekst zaszyfrowany wygląda jak szum.

### 6.5. Steganaliza – atak chi-kwadrat *(dodatek)*

**Co to:** test statystyczny (Westfeld–Pfitzmann), który wykrywa LSB po histogramie – osadzanie
wyrównuje liczności par wartości (2i, 2i+1). **Po co:** sprawdza, czy ukrycie wiadomości da się wykryć
bez znajomości hasła. p ≈ 1 oznacza „wykryto wiadomość”.

| obraz | p (25% obrazu) | p (50%) | p (100%) |
|---|---|---|---|
| czysty nośnik | 0,000 | 0,000 | 0,000 |
| 50% pojemności, sekwencyjnie | 0,995 | 1,000 | 0,000 |
| 50% pojemności, losowo | 0,000 | 0,000 | 0,000 |
| 100% pojemności | 1,000 | 1,000 | 1,000 |

![chi2](wyniki/atak_chi2.png)

Zapis sekwencyjny i pełne wypełnienie są wykrywane; wiadomość rozproszona pseudolosowo (50% pojemności)
– nie.

### 6.6. Patchwork

Scena 512×512, identyfikator `PUT!` (4 B = 32 bity + grupa obecności, k = 3971 par na grupę):

| δ | PSNR [dB] | S | z | wykryto | odczytany ID |
|---|---|---|---|---|---|
| 1 | 48,1 | 2,40 | 2,9 | nie | PUT! |
| 2 | 42,1 | 4,40 | 5,3 | tak | PUT! |
| 3 | 38,6 | 6,39 | 7,7 | tak | PUT! |
| 5 | 34,2 | 10,38 | 12,5 | tak | PUT! |

*(dodatek)* **Odporność (δ = 3) w porównaniu z LSB.** **Po co:** pokazuje różnicę zastosowań obu
algorytmów – patchwork ma przetrwać przetworzenie obrazu, LSB nie. Ataki (kompresja JPEG, szum) są
wykonywane w pamięci programu testowego; sama aplikacja zapisuje tylko BMP.

| atak | z | wykryto | odczytany ID | wiadomość LSB |
|---|---|---|---|---|
| brak | 7,7 | tak | PUT! | odczytana |
| JPEG q=90 | 5,6 | tak | PUT! | zniszczona |
| JPEG q=75 | 3,3 | nie (poniżej progu) | PUT! | zniszczona |
| JPEG q=50 | 1,9 | nie | „PU!” | zniszczona |
| szum gaussowski σ=5 | 7,5 | tak | PUT! | zniszczona |

![patchwork](wyniki/patchwork_z.png)

Fałszywe alarmy: dla 600 prób z obrazem bez znaku lub złym kluczem z ∈ [−3,0; 3,3], czyli zawsze
poniżej progu 4 (dobry klucz: z ≈ 6–8).

### 6.7. Aplikacja

Przetestowano wszystkie polecenia wiersza poleceń (zapis wejścia i wyjścia – `wyniki/testy.md`, p. 8),
w tym odrzucenie nośnika PNG i nazwy wyniku `.png` z komunikatem o obsłudze wyłącznie BMP,
oraz menu interaktywne (ukrycie tekstu wpisanego z klawiatury w bitach 0,1 kanałów G, B pionowo
i jego odczyt). Plik ukryty z szyfrowaniem i kolejnością losową został odczytany identycznie;
złe hasło zostało odrzucone.

## 7. Wnioski (zad. 7)

1. **LSB** pozwala ukryć dużą ilość danych (1/8 rozmiaru bitmapy na każdy wykorzystany bit) przy
   niewidocznych zmianach: dla 1 bitu PSNR ≈ 51 dB, dla 2 bitów ≈ 44 dB. Każdy dodatkowy (lub wyższy)
   bit obniża PSNR o ok. 6 dB; powyżej 3 bitów zmiany stają się widoczne w gładkich obszarach.
   Rozsądny kompromis to 1–2 bity.
2. Implementacja jest poprawna – we wszystkich testach (obrazy BMP kolorowe i szare, różne parametry,
   wiadomości tekstowe i binarne do 98 kB) wiadomość odczytano bez żadnego błędu. Nagłówek ze
   znacznikiem, długością, parametrami i CRC32 pozwala odbiorcy odczytać wiadomość bez znajomości
   parametrów oraz wykryć brak lub uszkodzenie wiadomości; kontrola pojemności chroni przed próbą
   osadzenia zbyt dużej wiadomości.
3. LSB jest **kruchy**: kompresja JPEG (nawet q=95), szum, skalowanie niszczą wiadomość – nośnik musi
   być przechowywany w formacie bezstratnym – dlatego aplikacja przyjmuje i zapisuje wyłącznie BMP
   (nieskompresowana bitmapa), a inne formaty odrzuca.
4. Sekwencyjny LSB jest łatwo **wykrywalny** statystycznie (atak χ²) – wykrywa nawet granicę wiadomości.
   Rozproszenie bitów pseudolosową permutacją z hasła i częściowe wykorzystanie pojemności
   uniemożliwiły wykrycie tym testem. Steganografia nie zastępuje kryptografii: wiadomość należy
   szyfrować (AES-GCM), bo jawny tekst ma rozpoznawalną strukturę, a złe hasło jest wtedy wykrywane.
5. **Patchwork** przenosi tylko kilka bajtów, ale jest **odporny**: znak wodny przetrwał szum i JPEG
   q=90, a identyfikator odczytano bezbłędnie nawet przy JPEG q=75. Siła znaku δ to kompromis między
   jakością (PSNR) a odpornością; detekcja jest pewna (0 fałszywych alarmów, z ≈ 6–8 wobec |z| < 3,3
   bez znaku). Nadaje się do znakowania praw autorskich, LSB – do ukrytej komunikacji.
