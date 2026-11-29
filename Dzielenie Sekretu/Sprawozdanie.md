# Kryptografia wizualna – sprawozdanie

**Cel ćwiczenia:** zapoznanie się z metodami ukrywania wiadomości i schematami progowymi,
implementacja algorytmu podziału obrazu z ukrytą wiadomością na 2 udziały oraz składania udziałów.

**Aplikacja:** *KryptoWizja 1.0*, autor: Mateusz Chlebosz. Język: Python 3.13.

| Plik | Zawartość |
|---|---|
| `kw.py` | rdzeń: macierze bazowe, podział na udziały, nakładanie (OR), redukcja szumu, binaryzacja, wczytywanie/zapis |
| `aplikacja.py` | aplikacja: interfejs graficzny (Tkinter) z zakładką **INFO** oraz interfejs wiersza poleceń |
| `testy.py` | testy (T1–T9) – generuje obrazy testowe w `obrazy/`, rysunki i raport `wyniki/testy.md` |
| `requirements.txt` | wymagane biblioteki |
| `obrazy/` | obrazy wejściowe: `L.png` (przykład z materiałów), `sekret_tekst.png`, `kolorowy.png`, `szary.png` |
| `wyniki/` | udziały, nałożenia, zestawienia, zrzuty ekranu GUI, raport z testów |

Uruchomienie:

```
pip install -r requirements.txt
python aplikacja.py                                   # GUI
python aplikacja.py info                              # opis algorytmu i pomoc
python aplikacja.py podziel obrazy/sekret_tekst.png   # wersja najprostsza 1x2 → katalog udzialy/
python aplikacja.py zloz udzialy/sekret_tekst_1x2_udzial1.png udzialy/sekret_tekst_1x2_udzial2.png
python testy.py                                       # wszystkie testy i rysunki
```

---

## 1. Opis algorytmu i prosty przykład

### 1.1 Idea

Kryptografię wizualną zaproponowali Naor i Shamir (Eurocrypt '94). Obraz czarno-biały
z tajną wiadomością dzieli się na **udziały** – obrazy, które osobno wyglądają jak losowy
szum. Po nałożeniu udziałów (np. wydrukowanych na przezroczystej folii) tajna wiadomość staje
się widoczna gołym okiem. Do odczytu nie są potrzebne żadne obliczenia.

Każdy piksel obrazu zostaje zastąpiony w każdym udziale blokiem **subpikseli**. Nałożenie folii
działa jak suma logiczna OR: subpiksel jest czarny, jeśli jest czarny na którejkolwiek folii.

### 1.2 Wersja najprostsza – 2 udziały, 2 subpiksele (schemat „1×2”)

Konwencja: 1 = czarny, 0 = biały. Zbiory macierzy (wiersz *i* to blok w udziale *i*):

```
M0 (piksel biały) = { [0 1]   [1 0] }      M1 (piksel czarny) = { [1 0]   [0 1] }
                    { [0 1] , [1 0] }                           { [0 1] , [1 0] }
```

Algorytm podziału, dla każdego piksela sekretu:

1. wylosuj z prawdopodobieństwem ½ jedną z dwóch macierzy odpowiedniego zbioru
   (M0 dla piksela białego, M1 dla czarnego),
2. wiersz 1 zapisz jako parę subpikseli w udziale 1, wiersz 2 jako parę w udziale 2.

Inaczej mówiąc: w udziale 1 losujemy wzór `■□` albo `□■`. Dla piksela **białego** udział 2
dostaje **ten sam** wzór, a dla **czarnego** wzór **przeciwny**. Po nałożeniu:

| piksel sekretu | udział 1 | udział 2 | nałożenie (OR) | wygląd |
|---|---|---|---|---|
| biały | `■□` / `□■` | `■□` / `□■` (ten sam) | `■□` / `□■` | szary (50% czerni) |
| czarny | `■□` / `□■` | `□■` / `■□` (przeciwny) | `■■` | czarny |

**Dlaczego jeden udział nic nie ujawnia:** w każdym udziale, niezależnie od koloru piksela,
wzór `■□` i `□■` występuje z prawdopodobieństwem ½. Rozkład udziału jest więc taki sam dla
każdego sekretu. To bezpieczeństwo doskonałe w sensie Shannona, analogiczne do szyfru
z kluczem jednorazowym: udział 1 pełni rolę klucza, a udział 2 to „sekret XOR klucz”.

**Składanie:** nałożenie udziałów (OR). W wersji najprostszej, zgodnie z poleceniem,
**nie korygujemy zniekształcenia formatu**, więc obraz jest 2× szerszy. Zostawiamy też
**zaszumienie**: tło jest szare zamiast białego.

### 1.3 Prosty przykład – litera „L” (z pliku `wizualna_przykład.pdf`)

Sekret 3×4 piksele → udziały 6×4 subpiksele (`python testy.py`, test T1):

![L 1x2](wyniki/T1_L_1x2.png)

Na nałożeniu wszystkie piksele litery są w pełni czarne (`■■`), a tło ma po jednym czarnym
subpikselu. Ostatni obraz pokazuje wynik po redukcji szumu (rozszerzenie, p. 1.4).

### 1.4 Rozszerzenia (po wersji najprostszej)

Polecenie wymienia je w części „dla chętnych”. Zrealizowano wszystkie cztery:

| Rozszerzenie z polecenia | Co to jest i po co | Realizacja |
|---|---|---|
| **korekcja zniekształcenia formatu** | wersja najprostsza rozciąga obraz 2× w poziomie; korekcja przywraca proporcje | schemat **2×2**: piksel → blok 2×2, jeden z 6 wzorów z 2 czarnymi subpikselami (druga część `wizualna_przykład.pdf`); dla białego piksela udział 2 dostaje ten sam wzór, dla czarnego – dopełniający |
| **4 lub więcej udziałów** | sekret widać dopiero po nałożeniu **wszystkich** n udziałów | schemat progowy **(n, n)** Naora–Shamira, 2 ≤ n ≤ 8, m = 2^(n−1) subpikseli; macierz B0 (biały) ma w kolumnach wektory o parzystej wadze, B1 (czarny) – o nieparzystej; dla n = 2 jest to dokładnie schemat 1×2 |
| **redukcja zaszumienia** | usuwa szare tło po nałożeniu | blok w całości czarny → piksel czarny, w przeciwnym razie biały; odtwarza sekret bit w bit (więc usuwa też zniekształcenie formatu), ale wymaga już komputera |
| **obrazy kolorowe (progowanie)** | pozwala podzielić dowolny obraz, nie tylko czarno-biały | konwersja do skali szarości i próg: Otsu (automatyczny) albo stały |

**Dodatki spoza polecenia** (niewymagane, dla wygody lub ilustracji):

- **n = 3** – polecenie mówi o 4 lub więcej udziałach; ogólny schemat (n, n) obejmuje też n = 3, więc pokazano go w testach.
- **dithering Floyda–Steinberga** – zamiast progu odcienie szarości oddaje gęstość kropek; to nie jest progowanie, tylko opcja dla zdjęć.
- **folie** – udział zapisany jako PNG z przezroczystością (biel = przezroczysta), żeby dało się go nałożyć w programie graficznym albo wydrukować na folii.

Formalnie implementacja wykorzystuje macierze bazowe B0, B1 (n×m). Udziały piksela powstają
przez losową permutację kolumn macierzy bazowej (zbiory M0/M1 z materiałów to właśnie wszystkie
takie permutacje). Do losowania służy generator `numpy` (PCG64) z ziarnem pobranym
z systemowego CSPRNG (`secrets`). Ziarno ustala się ręcznie tylko w testach, żeby rysunki były powtarzalne.

---

## 2. Specyfikacja założeń

| Pozycja | Specyfikacja |
|---|---|
| **Dane wejściowe – podział** | plik obrazu z tajną wiadomością. Wersja podstawowa: obraz czarno-biały. Rozszerzenie: dowolny obraz kolorowy lub w skali szarości (binaryzowany). Parametry: schemat (`1x2` – domyślny, `2x2`, `nxn` + liczba udziałów n), metoda binaryzacji i próg. |
| **Dane wyjściowe – podział** | n udziałów (PNG 1-bit), opcjonalnie folie (PNG RGBA), sekret po binaryzacji, podglądowe nałożenie i nałożenie po redukcji szumu. |
| **Dane wejściowe – składanie** | ≥ 2 pliki udziałów (PNG 1-bit lub folie RGBA) o identycznym rozmiarze. Opcja redukcji szumu (schemat rozpoznawany automatycznie po strukturze bloków). |
| **Dane wyjściowe – składanie** | obraz PNG 1-bit: nałożenie (OR) albo nałożenie po redukcji szumu. |
| **Rozmiar danych** | sekret W×H → udział: 1×2: **2W × H**; 2×2: **2W × 2H**; (n,n): blok 1×2, 2×2, 2×4, 4×4, 4×8 … (m = 2^(n−1) subpikseli). Przykład: 300×110 → 600×110 (1×2), 600×220 (2×2). Plik PNG 1-bit: ok. 1 bit na subpiksel przed kompresją. Szum kompresuje się słabo: udział 600×110 (66 000 bitów = 8,25 kB) zajmuje jako PNG ok. 6,4 kB. |
| **Format danych** | wejście: PNG, BMP, GIF, JPG, TIFF, PBM/PGM/PPM (Pillow). Wyjście: PNG (bezstratny – **nie wolno** zapisywać udziałów w JPG, bo kompresja stratna niszczy subpiksele). Wewnętrznie: tablica `numpy` typu `bool`, True = czarny. |
| **Ograniczenia** | sekret ≤ 4 mln pikseli; udział ≤ 64 mln subpikseli; 2 ≤ n ≤ 8. Kontrast maleje jak 1/m (dla n = 6 tylko 1/32), więc praktycznie użyteczne są n ≤ 4. Schemat jest „wszystko albo nic” (n z n). Udziały muszą być nałożone z dokładnością do subpiksela (test T6 – przesunięcie o 1 piksel daje szum). Każdego zestawu udziałów należy używać raz. Wersja 1×2 zniekształca proporcje. Wersje bez redukcji dają szare tło. |
| **Środowisko programistyczne** | Python 3.13.13, numpy 2.4.5, Pillow 13.0.0, Tkinter 8.6 (GUI). Do testów: matplotlib 3.11.2, scipy 1.18.1. Edytor: dowolny (VS Code). |
| **Środowisko wykonawcze** | dowolny system z Pythonem ≥ 3.10 i bibliotekami z `requirements.txt` (testowano: Windows 11). GUI wymaga środowiska graficznego, a CLI działa także bez niego. |

---

## 3. Interfejs użytkownika

Aplikacja ma **interfejs graficzny** (domyślny, główny) oraz – jako dodatek do skryptów i testów – **interfejs wiersza poleceń**.
W pasku tytułu okna widnieje nazwa aplikacji i autor. Zakładka **INFO / Pomoc** zawiera opis
algorytmu, specyfikację danych i pomoc (ten sam tekst wyświetla `python aplikacja.py info`).

**Zakładka „Podział obrazu”:** wczytaj obraz → wybierz schemat (1×2, 2×2, (n,n) + n) i
binaryzację → „Podziel”. Podgląd pokazuje obraz wejściowy, sekret binarny, udziały, nałożenie
n−1 udziałów (dla n ≥ 3), nałożenie wszystkich i wynik redukcji szumu. Pasek stanu informuje,
czy złożenie odtworzyło sekret.

![GUI 1x2](wyniki/gui_podzial_1x2.png)

![GUI 3x3](wyniki/gui_podzial_3x3.png)

**Zakładka „Składanie udziałów”:** dodaj ≥ 2 pliki udziałów (mogą być też folie RGBA) →
opcjonalnie „redukcja zaszumienia” → „Nałóż” → „Zapisz wynik”.

![GUI składanie](wyniki/gui_skladanie.png)

![GUI info](wyniki/gui_info.png)

**Obsługa błędów:** wszystkie błędy danych zgłaszane są wyjątkiem `KWError` z czytelnym
komunikatem po polsku. GUI pokazuje je w oknie dialogowym (globalny `report_callback_exception`
przechwytuje też wyjątki nieprzewidziane), a CLI wypisuje je na stderr i kończy się kodem 1.
Obsłużone przypadki: brak pliku, plik nie będący obrazem, za duży obraz, zła liczba udziałów,
próg spoza zakresu, mniej niż 2 udziały, udziały o różnych rozmiarach, nierozpoznany schemat
przy redukcji, brak wczytanego obrazu lub udziałów przy kliknięciu przycisku, błędy zapisu.
Przykłady w teście T8.

---

## 4. Implementacja

Najważniejsze fragmenty `kw.py`:

```python
def basis_matrices(s):                      # (B0, B1), wiersze = udziały, 1 = czarny
    if s.name == "1x2": return [[0,1],[0,1]], [[0,1],[1,0]]
    if s.name == "2x2": return [[1,1,0,0],[1,1,0,0]], [[1,1,0,0],[0,0,1,1]]
    cols = wszystkie wektory n-bitowe
    return cols o parzystej wadze (T), cols o nieparzystej wadze (T)   # (n,n)

def split(secret, scheme, seed=None):
    base = B1 tam, gdzie piksel czarny, w p.p. B0         # (P, n, m) – wektoryzacja numpy
    perm = argsort(rng.random((P, m)))                    # niezależna losowa permutacja kolumn
    rows = take_along_axis(base, perm)                    # macierz z M0 / M1 dla każdego piksela
    udział_i = rows[:, i, :] ułożone w bloki bh×bw        # (H·bh, W·bw)

def stack(shares):       return OR wszystkich udziałów
def reduce_noise(st, s): return blok.all()                # blok w całości czarny → czarny
```

* Cała operacja jest wektorowa (bez pętli po pikselach), więc obraz 1000×1000 dzieli się w ok. 0,1–0,3 s (T9).
* Losowa permutacja kolumn macierzy bazowej (`argsort` losowych liczb) daje każdą z m!
  permutacji z równym prawdopodobieństwem, czyli jednostajny wybór macierzy z M0/M1.
* `guess_scheme` rozpoznaje schemat przy składaniu. Każdy blok udziału ma dokładnie m/2 czarnych
  subpikseli, więc wystarczy sprawdzić, który podział na bloki spełnia ten warunek.
* `load_share` przyjmuje zarówno PNG 1-bit, jak i folie RGBA (czerń = kanał alfa).

---

## 5. Testy i ich wyniki

Wszystkie testy wykonuje `python testy.py`. Pełny raport z tabelami i rysunkami: [wyniki/testy.pdf](wyniki/testy.pdf)
(źródło generowane przez skrypt: `wyniki/testy.md`).
**Wszystkie sprawdzenia zaliczone.**

### T2. Wersja najprostsza (zadanie 1): 1×2, dwa udziały

Sekret: napis 300×110. Udziały 600×110 (pojedyncze pliki: `wyniki/T2_1x2_udzial1.png`,
`wyniki/T2_1x2_udzial2.png`, nałożenie `wyniki/T2_1x2_nalozenie.png`).

![T2](wyniki/T2_1x2_zestawienie.png)

* każdy piksel czarny → po nałożeniu 2/2 subpiksele czarne ✅, każdy biały → dokładnie 1/2 ✅;
* każdy blok udziału ma dokładnie 1 czarny subpiksel, więc udziały mają jednolitą szarość ✅;
* napis jest wyraźnie czytelny po nałożeniu, rozciągnięty 2× w poziomie, na szarym tle.

### T3. Korekcja formatu – schemat 2×2

![T3](wyniki/T3_2x2_zestawienie.png)

Proporcje zachowane. Czarny → 4/4, biały → 2/4 ✅. Użyto wszystkich 6 wzorów ✅.
Redukcja szumu odtwarza sekret bit w bit ✅.

### T4. Schemat (n, n) – 3 i 4 udziały

![T4 3x3](wyniki/T4_3x3_zestawienie.png)

![T4 4x4](wyniki/T4_4x4_zestawienie.png)

Nałożenie **n−1** udziałów daje w każdym bloku tyle samo czarnych subpikseli dla piksela białego
i czarnego (3/4 dla n = 3, 7/8 dla n = 4), więc obraz jest jednolitym szumem bez śladu napisu ✅.
Dopiero nałożenie wszystkich n udziałów odsłania wiadomość (biały m−1, czarny m) ✅.

### T5. Obrazy kolorowe i w skali szarości

![T5 kolorowy](wyniki/T5_kolorowy.png)

![T5 szary](wyniki/T5_szary.png)

Próg Otsu dobiera się automatycznie (147 i 150) i dobrze oddziela figury od tła. Próg stały 100
gubi jaśniejsze obiekty (zielony trójkąt). Dithering zachowuje informację o jasności (koło
i prostokąt mają różną gęstość kropek), ale po nałożeniu obraz jest mniej czytelny, bo szum
schematu nakłada się na szum ditheringu. W obu przypadkach redukcja szumu odtwarza obraz binarny dokładnie ✅.

### T6. Bezpieczeństwo (dodatek)

**Co to:** sprawdzenie, czy pojedynczy udział (albo n−1 udziałów) zdradza cokolwiek o sekrecie.
**Po co:** to podstawowa własność kryptografii wizualnej. Polecenie nie każe jej badać, ale test
potwierdza, że losowanie wzorów jest zaimplementowane poprawnie.
**Metoda:** test χ² niezależności między kolorem piksela sekretu a wzorem bloku w udziale;
p > 0,05 oznacza brak zależności.

| Schemat | Analizowane | p |
|---|---|---:|
| 1×2 | udział 1 / udział 2 | 0,431 / 0,11 |
| 2×2 | udział 1 / udział 2 | 0,584 / 0,945 |
| (3,3) | dowolne 2 udziały razem | 0,85–0,89 |
| (4,4) | dowolne 3 udziały razem | 0,51–0,76 |
| *dla porównania:* nałożenie wszystkich | | **≈ 0** |

Wszystkie udziały: p ≫ 0,05, a każdy blok ma tyle samo czarnych subpikseli, więc udział jest
jednolicie szary. Dopiero nałożenie wszystkich udziałów zależy od sekretu (p ≈ 0) – to pokazuje,
że test potrafi wykryć zależność, gdy ona istnieje. Udział z innego podziału albo przesunięty
o 1 piksel daje sam szum.

![T6](wyniki/T6_bezpieczenstwo.png)

### T7. Kontrast i ekspansja (dodatek)

**Co to:** kontrast α = (h − l)/m mówi, o ile czarny piksel jest ciemniejszy od białego po nałożeniu
(h, l – liczba czarnych subpikseli, m – liczba subpikseli w bloku, czyli ile razy rośnie udział).
**Po co:** pokazuje koszt kolejnych udziałów – każdy dodatkowy udział zmniejsza kontrast o połowę.

| Schemat | blok | udział (sekret 300×110) | biały (l) | czarny (h) | kontrast α | zniekształcenie |
|---|---|---|---:|---:|---:|---|
| 1×2 | 1×2 | 600×110 | 1 | 2 | 0,500 | 2× poziomo |
| 2×2 | 2×2 | 600×220 | 2 | 4 | 0,500 | brak |
| (3,3) | 2×2 | 600×220 | 3 | 4 | 0,250 | brak |
| (4,4) | 2×4 | 1200×220 | 7 | 8 | 0,125 | 2× poziomo |

### T8. Obsługa błędów i CLI

Każdy błędny przypadek (brak pliku, uszkodzony plik, n = 12, próg 300, 1 udział, udziały
o różnych rozmiarach) kończy się czytelnym komunikatem i kodem 1 ✅. Podział przez CLI
(`wyniki/cli/`) i złożenie **folii RGBA z udziałem PNG** z redukcją szumu odtwarza sekret ✅.
Testy GUI (wczytanie, podział 1×2 i (3,3), składanie z redukcją, błąd „za mało udziałów”)
wykonano programowo; zrzuty ekranu są w p. 3.

### T9. Wydajność (dodatek)

**Co to:** czas podziału i złożenia obrazu 1000×1000 pikseli. **Po co:** pokazuje, że implementacja
wektorowa (bez pętli po pikselach) działa w ułamku sekundy także dla dużych obrazów.

| Schemat | podział | nałożenie + redukcja |
|---|---:|---:|
| 1×2 | 0,11 s | 0,012 s |
| 2×2 | 0,16 s | 0,020 s |
| (3,3) | 0,19 s | 0,019 s |
| (4,4) | 0,31 s | 0,024 s |

---

## 6. Wnioski

1. **Wersja najprostsza działa zgodnie z teorią.** Dwa udziały z dwoma subpikselami wystarczają,
   by ukryć dowolny obraz czarno-biały. Odczyt nie wymaga obliczeń, wystarczy nałożyć folie.
   Ceną jest **rozciągnięcie obrazu 2× w poziomie** i **szare tło** (kontrast 50%).
2. **Pojedynczy udział nie niesie żadnej informacji** (bezpieczeństwo doskonałe). Wzór w udziale
   jest losowany niezależnie od sekretu. Potwierdzają to testy χ² (p od 0,11 do 0,95) i stała
   gęstość czerni w udziale. Bezpieczeństwo zależy jednak od jakości losowości: przewidywalny
   generator zniweczyłby schemat. Dlatego aplikacja bierze ziarno z CSPRNG.
3. Schemat przypomina szyfr z kluczem jednorazowym. Udział 1 to „klucz”, który musi być losowy,
   tak długi jak obraz i **jednorazowy**. Dwa sekrety zakodowane z tym samym udziałem 1
   pozwoliłyby z udziałów 2 odczytać ich różnicę.
4. **Korekcja formatu (2×2)** zachowuje proporcje przy tym samym kontraście 50%, kosztem
   4× większego udziału. **Redukcja zaszumienia** odtwarza sekret bit w bit (test we wszystkich
   schematach), ale wymaga już komputera, czyli wychodzi poza „czysto wizualne” odszyfrowanie.
5. **Schemat (n, n)** uogólnia metodę na dowolną liczbę udziałów i pozostaje doskonale
   bezpieczny dla n−1 udziałów. Kontrast spada jednak wykładniczo (1/2^(n−1)), a rozmiar
   udziału rośnie wykładniczo. Już dla n = 4 (kontrast 1/8) odczyt okiem jest trudny, a dla
   n ≥ 5 praktycznie niemożliwy bez redukcji szumu. Schemat (k, n) z k < n wymagałby innych
   macierzy bazowych i byłby jeszcze mniej kontrastowy.
6. **Obrazy kolorowe** trzeba najpierw sprowadzić do obrazu binarnego. Próg Otsu daje
   najczytelniejszy wynik dla grafiki i tekstu. Dithering zachowuje półtony, ale po nałożeniu
   zlewają się one z szumem schematu.
7. **Ograniczenia praktyczne:** udziały muszą być zapisane bezstratnie (PNG) i nałożone
   z dokładnością do subpiksela. Przesunięcie o 1 piksel lub obcy udział dają sam szum.
   Ułatwia to weryfikację autentyczności, ale wymaga precyzyjnego druku i pasowania folii.

---

## 7. Załączniki

* Programy źródłowe: `kw.py`, `aplikacja.py`, `testy.py`. Program wykonuje się interpreterem
  Pythona (`python aplikacja.py`), a wymagane biblioteki są w `requirements.txt`.
* Obrazy testowe: `obrazy/`.
* Wyniki: `wyniki/` – udziały i nałożenia (`T2_*` – wersja najprostsza, `T3_*` – 2×2,
  `T4_*` – (n,n)), zestawienia `T*_zestawienie.png`, `T5_*.png`, `T6_bezpieczenstwo.png`,
  zrzuty GUI `gui_*.png`, udziały wygenerowane przez CLI (w tym folie) w `wyniki/cli/`
  i raport z testów [wyniki/testy.pdf](wyniki/testy.pdf) (źródło: `wyniki/testy.md`).
* Materiały źródłowe: `Kryptografia wizualna.pdf` (polecenie), `wizualna_przykład.pdf`,
  `kryptografia wizualna_skan.pdf`.
