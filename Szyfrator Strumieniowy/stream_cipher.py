"""Zadanie 3: szyfrator strumieniowy z generatorem BBS jako generatorem klucza.

Szyfrowanie i deszyfrowanie to ta sama operacja: c_i = m_i XOR k_i, m_i = c_i XOR k_i.
Wiadomość (dowolny plik) jest zamieniana na bity: 8 bitów na bajt, od najstarszego.
Klucz to ciąg BBS (plik .bin albo .txt z 0/1) o długości co najmniej długości wiadomości.

Użycie:
    python stream_cipher.py <wejście> <klucz> <wyjście>

    python stream_cipher.py dane/wiadomosci/message2.txt dane/ciagi_bbs/bbs4096_50k.bin szyfrogram.bin
    python stream_cipher.py szyfrogram.bin dane/ciagi_bbs/bbs4096_50k.bin odszyfrowane.txt
"""
import sys

from bbs import bits_to_bytes, bytes_to_bits, load_bits


def stream_encode(message_bits: list[int], key_bits: list[int]) -> list[int]:
    """XOR wiadomości z kluczem (szyfrowanie = deszyfrowanie)."""
    if len(key_bits) < len(message_bits):
        raise ValueError(f"Key too short: {len(key_bits)} bits, "
                         f"message has {len(message_bits)} bits.")
    return [m ^ k for m, k in zip(message_bits, key_bits)]


def load_message_as_bits(file_path: str) -> list[int]:
    with open(file_path, "rb") as f:
        return bytes_to_bits(f.read())


def save_encoded_message(encoded_bits: list[int], output_file_path: str) -> None:
    with open(output_file_path, "wb") as f:
        f.write(bits_to_bytes(encoded_bits))


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__)
        return 1
    input_file, key_file, output_file = argv[1:]

    try:
        key_bits = load_bits(key_file)
        message_bits = load_message_as_bits(input_file)
        encoded_bits = stream_encode(message_bits, key_bits)
        save_encoded_message(encoded_bits, output_file)
    except (OSError, ValueError) as e:
        print(f"Error: {e}")
        return 1

    print(f"Input:  {input_file} ({len(message_bits)} bits)")
    print(f"Key:    {key_file} ({len(key_bits)} bits, {len(message_bits)} used)")
    print(f"Output: {output_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
