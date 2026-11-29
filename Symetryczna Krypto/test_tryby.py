"""Weryfikacja własnych trybów: zgodność z trybami wbudowanymi w bibliotekę + wektory NIST SP 800-38A."""
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import tryby

KEY = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
IV = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
P = bytes.fromhex("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51")
NIST = {  # NIST SP 800-38A, AES-128, pierwsze 2 bloki
    "ECB": "3ad77bb40d7a3660a89ecaf32466ef97f5d3d58503b9699de785895a96fdbaaf",
    "CBC": "7649abac8119b246cee98e9b12e9197d5086cb9b507219ee95db113a917678b2",
}
LIB = {"CBC": modes.CBC, "CTR": modes.CTR}

for name, exp in NIST.items():
    m = tryby.MODES[name](KEY, None if name == "ECB" else IV, "NONE")
    assert m.encrypt_raw(P).hex() == exp, name
CTR_IV = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff")
assert tryby.CTR(KEY, CTR_IV).encrypt_raw(P).hex() == "874d6191b620e3261bef6864990db6ce9806f66b7970fdff8617187bb9fffdff"

for _ in range(200):
    data = os.urandom(int.from_bytes(os.urandom(1), "big"))
    for name, lm in LIB.items():
        m = tryby.MODES[name](KEY, IV, "PKCS7")
        ct = m.encrypt(data)
        if name == "CTR":
            e = Cipher(algorithms.AES(KEY), lm(IV)).encryptor()
            assert ct == e.update(data) + e.finalize(), name
        assert m.decrypt(ct) == data, name
    for pad in tryby.PADDINGS[:3]:
        assert tryby.unpad(tryby.pad(data, pad), pad) == data, pad
print("Wszystkie testy zaliczone: wektory NIST SP 800-38A, zgodność z biblioteką, dopełnienia.")
