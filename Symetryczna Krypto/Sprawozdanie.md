# Badanie jakości szyfrów blokowych – sprawozdanie

**Cel ćwiczenia:** zapoznanie się z trybami pracy szyfratorów blokowych, ich wydajnością
oraz odpornością na modyfikacje szyfrogramu.

## 1. Środowisko i pliki

- Python 3.13, biblioteka `cryptography` 46.0.3 (backend OpenSSL), `matplotlib` (wykres).
- Szyfr blokowy: **AES** (blok 128 bitów, klucz 128/192/256 bitów; w badaniach AES-128).

| Plik | Zawartość |
|---|---|
| `tryby.py` | AES-ECB z biblioteki jako *czarna skrzynka* + własne tryby **ECB, CBC, CTR** i metody dopełniania |
| `modyfikacje.py` | modyfikacje szyfrogramu (zad. 7) i analiza wyniku deszyfrowania (zad. 8) |
| `zad1_pomiar_czasu.py` | pomiar czasów szyfrowania/deszyfrowania (zad. 1) |
| `badania.py` | badania z zad. 5–9, generuje `wyniki/badania.html` i `wyniki/badania.md` |
| `aplikacja.py` | aplikacja interaktywna – użytkownik ustala tryb, klucz, IV, dopełnienie (program podpowiada wartości) |
| `test_tryby.py` | weryfikacja implementacji (wektory NIST SP 800-38A, zgodność z trybami biblioteki) |

Uruchomienie:

```
python zad1_pomiar_czasu.py      # opcjonalnie rozmiary w MB, np. 1 10 50
python badania.py
python aplikacja.py
python test_tryby.py
```

## 2. Zadanie 1 – tryby dostępne w bibliotece i pomiar czasu

Zadanie 1 dotyczy trybów **dostępnych w bibliotece** (polecenie: „we wszystkich dostępnych
trybach”), dlatego mierzono wszystkie, a nie tylko trzy zaimplementowane samodzielnie (ECB, CBC, CTR).
Biblioteka `cryptography` udostępnia dla AES tryby: **ECB, CBC, CFB (128-bit), CFB8, OFB, CTR, GCM**
(szyfrowanie uwierzytelnione) oraz **XTS** (szyfrowanie dysków; klucz 2×128 bit, dane
szyfrowane sektorami po 4 KiB z numerem sektora jako *tweak* – OpenSSL ogranicza jedną
jednostkę danych XTS do 16 MB). Pomiar: pliki losowe 1 MB, 10 MB i 50 MB, najlepszy z 3 pomiarów.

Pełne wyniki: `wyniki/zad1_czasy.md`, `wyniki/zad1_czasy.csv`, wykres `wyniki/zad1_czasy.png`.

Przepustowość dla pliku 50 MB [MB/s]:

| Tryb | biblioteka szyfr. | biblioteka deszyfr. | własna szyfr. | własna deszyfr. |
|---|---:|---:|---:|---:|
| ECB  | 2747 | 2170 | 2810 | 2552 |
| CBC  | 1195 | 2521 | 3,6 | 272 |
| CFB  | 630  | 714  | – | – |
| CFB8 | 49,9 | 52,5 | – | – |
| OFB  | 967  | 947  | – | – |
| CTR  | 2538 | 2669 | 58 | 59 |
| GCM  | 2488 | 2880 | – | – |
| XTS  | 317  | 415  | – | – |

![czasy](wyniki/zad1_czasy.png)

**Interpretacja:**

- Czas rośnie liniowo z rozmiarem pliku we wszystkich trybach (koszt stały na blok).
- **Najszybsze są tryby dające się zrównoleglić:** ECB, CTR, GCM (CTR + GHASH) – ok. 2,5–2,8 GB/s.
  Procesor z instrukcjami AES-NI przetwarza wtedy kilka bloków jednocześnie (potokowo).
- **CBC:** szyfrowanie ok. 2× wolniejsze od deszyfrowania. Szyfrowanie jest sekwencyjne
  (`C_i` zależy od `C_{i-1}`), natomiast deszyfrowanie można zrównoleglić, bo wszystkie `C_{i-1}` są znane.
- **CFB i OFB** są sekwencyjne w obu kierunkach (sprzężenie zwrotne), stąd ok. 600–1000 MB/s.
- **CFB8** jest ok. 13× wolniejszy od CFB-128 (50 MB/s wobec 630–714 MB/s). Wywołuje AES dla każdego
  bajtu zamiast dla każdego bloku, czyli 16× częściej; zmierzone spowolnienie jest trochę mniejsze
  niż 16×, bo część czasu to narzut niezależny od liczby wywołań AES.
- **XTS** jest wolniejszy z powodu dodatkowego szyfrowania tweaka i mnożenia w GF(2¹²⁸) dla każdego bloku
  oraz (w tym pomiarze) narzutu na tworzenie obiektu dla każdego sektora.
- **Własne implementacje** (dla porównania): ECB jest tak samo szybki jak w bibliotece (jedno wywołanie
  dla całych danych), deszyfrowanie CBC to jedno wywołanie ECB + XOR (ok. 270 MB/s). CTR szyfruje
  wszystkie bloki licznika jednym wywołaniem ECB, ale budowanie liczników w Pythonie ogranicza go do
  ok. 58 MB/s (ok. 45× wolniej niż CTR z biblioteki). Najwolniejsze jest szyfrowanie CBC – pętla
  blok po bloku w Pythonie daje 3,6 MB/s, ok. 330× wolniej niż CBC z biblioteki; dominuje narzut
  interpretera na każde wywołanie AES.

## 3. Zadania 2–4 – implementacja

Z biblioteki wykorzystano **wyłącznie AES w trybie ECB** (klasa `AesEcbBlackBox`), traktowany jako
funkcja `E_K(blok)` / `D_K(blok)`. Pozostałe tryby zaimplementowano samodzielnie: obowiązkowy **CBC**
oraz – jako „inny wybrany” – **CTR**. CTR wybrano jako najprostszy: nie ma sprzężenia zwrotnego,
każdy blok to `P_i ⊕ E(licznik_i)`, nie wymaga dopełnienia, a szyfrowanie i deszyfrowanie to ta sama operacja.

| Tryb | Szyfrowanie | Deszyfrowanie | Dopełnienie |
|---|---|---|---|
| ECB | `C_i = E(P_i)` | `P_i = D(C_i)` | wymagane |
| CBC | `C_i = E(P_i ⊕ C_{i-1})`, `C_{-1}=IV` | `P_i = D(C_i) ⊕ C_{i-1}` | wymagane |
| CTR | `C_i = P_i ⊕ E(nonce + i)` | jak szyfrowanie | niepotrzebne |

Poprawność potwierdzono wektorami testowymi **NIST SP 800-38A** (F.1.1, F.2.1, F.5.1)
oraz porównaniem z trybami wbudowanymi w bibliotekę na 200 losowych wiadomościach (`test_tryby.py`).

**Parametry ustala użytkownik** (`aplikacja.py`): tryb, klucz (128/192/256 bit, HEX), IV lub
nonce (128 bit, HEX) i metodę dopełnienia; program proponuje losowy klucz/IV z `os.urandom`
i dopełnienie PKCS#7 (Enter = akceptacja sugestii).

**Metody dopełniania** (dla ECB i CBC): PKCS#7 (domyślna), ANSI X.923, ISO/IEC 7816-4,
dopełnienie zerami (niejednoznaczne, gdy wiadomość kończy się bajtem 0x00) oraz brak dopełnienia
(tylko dla długości będącej wielokrotnością 16 B). W PKCS#7 wiadomość o długości będącej
wielokrotnością bloku dostaje **cały dodatkowy blok** `10 10 … 10` – widać to w badaniach
(wiadomość 80 B → szyfrogram 96 B). Tryb CTR działa jak szyfr strumieniowy – szyfrogram ma długość
wiadomości.

**Alfabet (zad. 4):** wejściowy i wyjściowy – dowolne bajty 0x00–0xFF (256 symboli). Tekst jest
kodowany w UTF-8, więc obsługiwane są również polskie znaki (2 bajty na znak). Szyfrogram
prezentowany jest jako HEX, bity i Base64, ponieważ zawiera bajty niedrukowalne.

## 4. Zadania 5–9 – przebieg badań

Parametry: klucz `2b7e151628aed2a6abf7158809cf4f3c`, IV `000102030405060708090a0b0c0d0e0f`,
dopełnienie PKCS#7, modyfikowany blok szyfrogramu **C1** (drugi blok).

Wiadomości testowe:

1. podstawowa – `Badanie jakosci szyfrow blokowych: AES-128 w trybach ECB, CBC oraz CTR. Test 123` (80 B, 5 bloków),
2. jednakowe znaki – `A` × 64,
3. kolejne znaki alfabetu – `A…Za…z0…9+/` (64 B),
4. prosty znany tekst – początek „Pana Tadeusza” (104 B, 6,5 bloku).

Pełny raport z kolorowaniem bloków na przemian, reprezentacją HEX/tekst/bity, wszystkimi
parami wiadomość jawna/szyfrogram oraz wynikami deszyfrowania (bajty różne od oryginału na
czerwono): **`wyniki/badania.html`**. Tabele zbiorcze: `wyniki/badania.md`.

**Zad. 6:** we wszystkich trybach i dla wszystkich wiadomości deszyfrowanie było poprawne
(odszyfrowana wiadomość identyczna z jawną).

### Wyniki modyfikacji (wiadomość podstawowa)

Zapis `P1(16B)` – blok jawny nr 1 zniekształcony w 16 bajtach; „przesunięte” – bloki nienaruszone,
ale na innej pozycji (po usunięciu lub powieleniu bloku).

| Modyfikacja | ECB | CBC | CTR |
|---|---|---|---|
| a) usunięcie bloku C1 | 0 uszk., reszta przesunięta | P1(16B), reszta przesunięta | wszystko od P1 uszk. |
| b) powielenie bloku C1 | 0 uszk. (P1 dwukrotnie) | P2(16B), reszta przesunięta | wszystko od P2 uszk. |
| c) zamiana C1 ↔ C2 | 0 uszk. (P1, P2 zamienione) | P1, P2, P3(16B) | P1, P2 |
| d) zmiana 1 bitu | P1(16B) | P1(16B) + P2(**1 bit**) | P1(**1 bit**) |
| d) zmiana 1 bajtu | P1(16B) | P1(16B) + P2(1B) | P1(1B) |
| e) zamiana 2 bajtów w bloku | P1(16B) | P1(16B) + P2(2B) | P1(2B) |
| f) usunięcie 1 bajtu | **odrzucony** (długość ≠ k·16), zły padding | **odrzucony**, zły padding | od 6. bajtu P1 do końca uszk. |

Wyniki dla pozostałych wiadomości są takie same co do charakteru (tabele w `wyniki/badania.md`).

### Obserwacje szczegółowe

- **ECB** – modyfikacje na poziomie całych bloków (usunięcie, powielenie, zamiana) dają
  *poprawnie wyglądający* tekst jawny z poprawnym dopełnieniem; odbiorca nie ma możliwości ich
  wykrycia. Zmiana bitu niszczy dokładnie jeden blok (efekt lawinowy AES – ok. 64 z 128 bitów).
- **CBC** – zmiana bitu w `C_i` niszczy cały `P_i` i zmienia **dokładnie ten sam bit** w
  `P_{i+1}` (manipulacja typu *bit-flipping* na kolejnym bloku). Usunięcie/powielenie/zamiana
  bloku psuje tylko bloki „na styku” – CBC samosynchronizuje się po jednym bloku.
- **CTR** – strumień klucza nie zależy od szyfrogramu: zmiana bitu w szyfrogramie zmienia
  **dokładnie ten sam bit tekstu jawnego i nic więcej** – atakujący może precyzyjnie zmienić treść
  (np. kwotę), znając jej położenie. Usunięcie/wstawienie bloku lub bajtu przesuwa strumień
  klucza i niszczy całą dalszą część wiadomości.
- **Usunięcie 1 bajtu** – ECB i CBC odrzucają szyfrogram (długość nie jest wielokrotnością
  bloku; dodatkowo błędne dopełnienie). CTR tego nie wykrywa, a dalsza część wiadomości jest bezużyteczna.

### Zad. 9 – wpływ treści wiadomości

- **Jednakowe znaki (`A`×64):** w **ECB** wszystkie 4 bloki szyfrogramu są identyczne
  (`6c2a3fd93aa7b417c5438d26a4619519`) – szyfrogram ujawnia strukturę tekstu jawnego. W pozostałych
  trybach bloki szyfrogramu są różne. Zamiana bloków w ECB dała wynik identyczny z oryginałem.
- **Blok dopełnienia:** dla wszystkich wiadomości o długości wielokrotności 16 B ostatni blok
  szyfrogramu ECB jest taki sam (`a254be88e037ddd9d79fb6411c3f9df8` = E(`10`×16)) – ECB przecieka
  informację nawet o samym dopełnieniu.
- **Kolejne znaki alfabetu / znany tekst:** w ECB różne bloki jawne → różne bloki szyfrogramu,
  ale te same bloki jawne zawsze dają ten sam szyfrogram (atak słownikowy na bloki).
- **Powtórzony nonce w CTR:** pierwszy blok szyfrogramu CTR (`129f03adf7045796…`) to `P_0 ⊕ E(IV)`,
  a dla tego samego IV strumień klucza jest zawsze ten sam. Przy znanym tekście jawnym (np. „Litwo!
  Ojczyzno moja!”) `C ⊕ P` ujawnia strumień klucza, którym można odszyfrować inną wiadomość
  zaszyfrowaną z tym samym nonce – dlatego **nie wolno powtarzać IV/nonce**.

## 5. Wnioski (zad. 11)

1. Żaden z badanych trybów (ECB, CBC, CTR) nie zapewnia **integralności** – każdą modyfikację
   szyfrogramu odszyfrowano bez błędu kryptograficznego (jedynie ECB/CBC odrzucają szyfrogram
   o długości niebędącej wielokrotnością bloku lub ze złym dopełnieniem). Do ochrony przed manipulacją
   potrzebny jest MAC lub tryb uwierzytelniony (np. **GCM**, dostępny w bibliotece i tak samo
   szybki jak CTR).
2. **Najbardziej wrażliwy na manipulację z zewnątrz: ECB** – bloki można usuwać, powielać
   i przestawiać, a wynik jest poprawnym tekstem z poprawnym dopełnieniem, bez żadnego śladu
   modyfikacji; dodatkowo ECB ujawnia powtórzenia w tekście jawnym. Zaraz za nim jest **CTR** –
   pozwala na precyzyjną zmianę dowolnego bitu tekstu jawnego (*bit-flipping*) bez uszkadzania
   reszty wiadomości.
3. **Najmniej wrażliwy: CBC** – każda modyfikacja niszczy co najmniej jeden cały blok (widoczne
   „śmieci”), a propagacja błędu jest ograniczona do 2 bloków, więc reszta wiadomości pozostaje
   czytelna. Automatycznie wykrywane są tylko zmiany długości o niepełny blok (zła długość lub złe
   dopełnienie); usunięcie, powielenie czy zamiana **całych** bloków daje poprawną długość
   i dopełnienie, więc zdradza je jedynie zniekształcony blok tekstu.
4. Pod względem propagacji błędów transmisji (przekłamanie bitu) najkorzystniejszy jest CTR
   (1 bit → 1 bit), a pod względem utraty synchronizacji (zgubiony cały blok) – CBC, który
   synchronizuje się po jednym bloku.
5. Pod względem wydajności najlepsze są tryby równoległe (ECB, CTR, GCM). Biorąc pod uwagę
   bezpieczeństwo i szybkość, w praktyce należy stosować **GCM** (lub CTR/CBC + HMAC), nigdy ECB,
   a IV/nonce musi być unikalny dla każdej wiadomości.
