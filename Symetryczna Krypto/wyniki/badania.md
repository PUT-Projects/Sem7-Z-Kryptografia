Klucz `2b7e151628aed2a6abf7158809cf4f3c`, IV `000102030405060708090a0b0c0d0e0f`, dopełnienie PKCS7, modyfikowany blok C1.

Oznaczenia: *OK* – blok zgodny z oryginałem na tej samej pozycji, *przes.* – blok nienaruszony, ale na innej pozycji (np. po usunięciu/powieleniu bloku), *uszk.* – blok zniekształcony.


### Wiadomość podstawowa (kilka bloków)

| Modyfikacja | ECB | CBC | CTR |
|---|---|---|---|
| 7a) usunięcie całego bloku C1 | OK 1, przes. 4, uszk. 0 | OK 1, przes. 3, uszk. 1: P1(16B) | OK 1, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B) |
| 7b) powielenie bloku C1 | OK 2, przes. 5, uszk. 0 | OK 2, przes. 4, uszk. 1: P2(16B) | OK 2, przes. 0, uszk. 4: P2(16B) P3(16B) P4(16B) P5(16B) |
| 7c) zamiana bloków C1 ↔ C2 | OK 4, przes. 2, uszk. 0 | OK 3, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B) | OK 3, przes. 0, uszk. 2: P1(16B) P2(16B) |
| 7d) zmiana 1 bitu (bajt 5, bit 0) w bloku C1 | OK 5, przes. 0, uszk. 1: P1(16B) | OK 4, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 4, przes. 0, uszk. 1: P1(1B) |
| 7d) zmiana 1 bajtu (bajt 5 XOR 0xFF) w bloku C1 | OK 5, przes. 0, uszk. 1: P1(16B) | OK 4, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 4, przes. 0, uszk. 1: P1(1B) |
| 7e) zamiana bajtów 3 ↔ 10 w bloku C1 | OK 5, przes. 0, uszk. 1: P1(16B) | OK 4, przes. 0, uszk. 2: P1(16B) P2(2B) | OK 4, przes. 0, uszk. 1: P1(2B) |
| 7f) usunięcie 1 bajtu (bajt 5) z bloku C1 | odrzucony (zła długość); OK 1, przes. 0, uszk. 4: P1(16B) P2(16B) P3(16B) P4(16B); zły padding | odrzucony (zła długość); OK 1, przes. 0, uszk. 4: P1(16B) P2(16B) P3(16B) P4(16B); zły padding | OK 1, przes. 0, uszk. 4: P1(11B) P2(16B) P3(16B) P4(16B) |

### Jednakowe znaki

| Modyfikacja | ECB | CBC | CTR |
|---|---|---|---|
| 7a) usunięcie całego bloku C1 | OK 3, przes. 1, uszk. 0 | OK 2, przes. 1, uszk. 1: P1(16B) | OK 1, przes. 0, uszk. 2: P1(16B) P2(16B) |
| 7b) powielenie bloku C1 | OK 4, przes. 2, uszk. 0 | OK 3, przes. 2, uszk. 1: P2(16B) | OK 2, przes. 0, uszk. 3: P2(16B) P3(16B) P4(16B) |
| 7c) zamiana bloków C1 ↔ C2 | identyczna z oryginałem | OK 2, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B) | OK 2, przes. 0, uszk. 2: P1(16B) P2(16B) |
| 7d) zmiana 1 bitu (bajt 5, bit 0) w bloku C1 | OK 4, przes. 0, uszk. 1: P1(16B) | OK 3, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 3, przes. 0, uszk. 1: P1(1B) |
| 7d) zmiana 1 bajtu (bajt 5 XOR 0xFF) w bloku C1 | OK 4, przes. 0, uszk. 1: P1(16B) | OK 3, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 3, przes. 0, uszk. 1: P1(1B) |
| 7e) zamiana bajtów 3 ↔ 10 w bloku C1 | OK 4, przes. 0, uszk. 1: P1(16B) | OK 3, przes. 0, uszk. 2: P1(16B) P2(2B) | OK 3, przes. 0, uszk. 1: P1(2B) |
| 7f) usunięcie 1 bajtu (bajt 5) z bloku C1 | odrzucony (zła długość); OK 1, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B); zły padding | odrzucony (zła długość); OK 1, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B); zły padding | OK 1, przes. 0, uszk. 3: P1(11B) P2(16B) P3(16B) |

### Kolejne znaki alfabetu

| Modyfikacja | ECB | CBC | CTR |
|---|---|---|---|
| 7a) usunięcie całego bloku C1 | OK 1, przes. 3, uszk. 0 | OK 1, przes. 2, uszk. 1: P1(16B) | OK 1, przes. 0, uszk. 2: P1(16B) P2(16B) |
| 7b) powielenie bloku C1 | OK 2, przes. 4, uszk. 0 | OK 2, przes. 3, uszk. 1: P2(16B) | OK 2, przes. 0, uszk. 3: P2(16B) P3(16B) P4(16B) |
| 7c) zamiana bloków C1 ↔ C2 | OK 3, przes. 2, uszk. 0 | OK 2, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B) | OK 2, przes. 0, uszk. 2: P1(16B) P2(16B) |
| 7d) zmiana 1 bitu (bajt 5, bit 0) w bloku C1 | OK 4, przes. 0, uszk. 1: P1(16B) | OK 3, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 3, przes. 0, uszk. 1: P1(1B) |
| 7d) zmiana 1 bajtu (bajt 5 XOR 0xFF) w bloku C1 | OK 4, przes. 0, uszk. 1: P1(16B) | OK 3, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 3, przes. 0, uszk. 1: P1(1B) |
| 7e) zamiana bajtów 3 ↔ 10 w bloku C1 | OK 4, przes. 0, uszk. 1: P1(16B) | OK 3, przes. 0, uszk. 2: P1(16B) P2(2B) | OK 3, przes. 0, uszk. 1: P1(2B) |
| 7f) usunięcie 1 bajtu (bajt 5) z bloku C1 | odrzucony (zła długość); OK 1, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B); zły padding | odrzucony (zła długość); OK 1, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B); zły padding | OK 1, przes. 0, uszk. 3: P1(11B) P2(16B) P3(16B) |

### Prosty znany tekst

| Modyfikacja | ECB | CBC | CTR |
|---|---|---|---|
| 7a) usunięcie całego bloku C1 | OK 1, przes. 5, uszk. 0 | OK 1, przes. 4, uszk. 1: P1(16B) | OK 1, przes. 0, uszk. 5: P1(15B) P2(16B) P3(16B) P4(16B) P5(16B) |
| 7b) powielenie bloku C1 | OK 2, przes. 6, uszk. 0 | OK 2, przes. 5, uszk. 1: P2(16B) | OK 2, przes. 0, uszk. 6: P2(15B) P3(16B) P4(16B) P5(16B) P6(16B) P7(8B) |
| 7c) zamiana bloków C1 ↔ C2 | OK 5, przes. 2, uszk. 0 | OK 4, przes. 0, uszk. 3: P1(16B) P2(16B) P3(16B) | OK 5, przes. 0, uszk. 2: P1(15B) P2(15B) |
| 7d) zmiana 1 bitu (bajt 5, bit 0) w bloku C1 | OK 6, przes. 0, uszk. 1: P1(16B) | OK 5, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 6, przes. 0, uszk. 1: P1(1B) |
| 7d) zmiana 1 bajtu (bajt 5 XOR 0xFF) w bloku C1 | OK 6, przes. 0, uszk. 1: P1(16B) | OK 5, przes. 0, uszk. 2: P1(16B) P2(1B) | OK 6, przes. 0, uszk. 1: P1(1B) |
| 7e) zamiana bajtów 3 ↔ 10 w bloku C1 | OK 6, przes. 0, uszk. 1: P1(16B) | OK 5, przes. 0, uszk. 2: P1(16B) P2(2B) | OK 6, przes. 0, uszk. 1: P1(2B) |
| 7f) usunięcie 1 bajtu (bajt 5) z bloku C1 | odrzucony (zła długość); OK 1, przes. 0, uszk. 5: P1(16B) P2(16B) P3(16B) P4(16B) P5(16B); zły padding | odrzucony (zła długość); OK 1, przes. 0, uszk. 5: P1(16B) P2(16B) P3(16B) P4(16B) P5(16B); zły padding | OK 1, przes. 0, uszk. 6: P1(11B) P2(16B) P3(16B) P4(16B) P5(16B) P6(8B) |
