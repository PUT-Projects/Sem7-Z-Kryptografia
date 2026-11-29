| Implementacja | Tryb | 1 MB szyfr. [ms] | 1 MB deszyfr. [ms] | 10 MB szyfr. [ms] | 10 MB deszyfr. [ms] | 50 MB szyfr. [ms] | 50 MB deszyfr. [ms] |
|---|---|---:|---:|---:|---:|---:|---:|
| biblioteka | ECB | 0.59 | 0.49 | 3.58 | 3.25 | 18.20 | 23.04 |
| biblioteka | CBC | 1.01 | 0.49 | 7.57 | 3.91 | 41.84 | 19.84 |
| biblioteka | CFB | 1.66 | 1.62 | 15.52 | 14.64 | 79.34 | 70.02 |
| biblioteka | CFB8 | 20.48 | 19.46 | 203.95 | 200.13 | 1002.69 | 951.68 |
| biblioteka | OFB | 1.18 | 1.07 | 10.62 | 10.42 | 51.69 | 52.83 |
| biblioteka | CTR | 0.49 | 0.56 | 3.77 | 3.81 | 19.70 | 18.73 |
| biblioteka | GCM | 0.48 | 0.45 | 3.32 | 3.32 | 20.09 | 17.36 |
| biblioteka | XTS | 2.28 | 1.91 | 26.23 | 28.00 | 157.63 | 120.46 |
| własna | ECB | 0.39 | 0.65 | 3.22 | 4.17 | 17.79 | 19.59 |
| własna | CBC | 297.50 | 3.16 | 2395.48 | 43.12 | 14043.88 | 183.95 |
| własna | CTR | 15.13 | 17.55 | 152.78 | 141.73 | 861.78 | 842.73 |

Przepustowość dla pliku 50 MB [MB/s]:

| Implementacja | Tryb | szyfrowanie | deszyfrowanie |
|---|---|---:|---:|
| biblioteka | ECB | 2747.0 | 2170.3 |
| biblioteka | CBC | 1194.9 | 2520.5 |
| biblioteka | CFB | 630.2 | 714.1 |
| biblioteka | CFB8 | 49.9 | 52.5 |
| biblioteka | OFB | 967.4 | 946.5 |
| biblioteka | CTR | 2538.0 | 2668.8 |
| biblioteka | GCM | 2488.2 | 2880.1 |
| biblioteka | XTS | 317.2 | 415.1 |
| własna | ECB | 2810.1 | 2552.4 |
| własna | CBC | 3.6 | 271.8 |
| własna | CTR | 58.0 | 59.3 |
