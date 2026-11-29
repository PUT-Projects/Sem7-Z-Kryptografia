#!/usr/bin/env bash
# Zadanie 9: uruchamia oficjalny pakiet NIST STS 2.1.2 (program `assess`) dla jednego
# ciągu 1 000 000 bitów i kopiuje wyniki do wyniki/nist_sts/.
#
# Wymaga Linuksa (np. Ubuntu w WSL) i skompilowanego pakietu:
#   unzip sts-2_1_2.zip && cd sts-2.1.2/sts-2.1.2 && make
#
# Użycie (z katalogu zadania, w WSL):
#   bash uruchom_nist_sts.sh <katalog_sts> [plik.bin]
#   bash uruchom_nist_sts.sh ~/sts-2.1.2/sts-2.1.2 dane/ciagi_bbs/bbs2048_1M.bin
set -euo pipefail

STS_DIR=$(realpath "$1")
INPUT=${2:-dane/ciagi_bbs/bbs2048_1M.bin}
OUT_DIR=wyniki/nist_sts
LENGTH=1000000

cp "$INPUT" "$STS_DIR/data/"
NAME=$(basename "$INPUT")

# Odpowiedzi na pytania programu assess:
#   0 - wejście z pliku, ścieżka, 1 - wszystkie 15 testów, 0 - domyślne parametry,
#   1 - jeden ciąg (bitstream), 1 - plik binarny
# assess nie zwraca poprawnego kodu wyjścia, dlatego "|| true" i sprawdzenie, czy powstał raport.
REPORT="$STS_DIR/experiments/AlgorithmTesting/finalAnalysisReport.txt"
rm -f "$REPORT"
( cd "$STS_DIR" && printf '0\ndata/%s\n1\n0\n1\n1\n' "$NAME" | ./assess "$LENGTH" > /dev/null ) || true
if [ ! -s "$REPORT" ]; then
    echo "assess nie utworzył raportu $REPORT" >&2
    exit 1
fi

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"
cp -r "$STS_DIR/experiments/AlgorithmTesting/." "$OUT_DIR/"
echo "Wyniki NIST STS dla $INPUT zapisane w $OUT_DIR/"
