# NIST STS 2.1.2 – podsumowanie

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
