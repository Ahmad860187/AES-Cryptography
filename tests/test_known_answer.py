# Known-answer tests.
# FIPS-197 Appendix C checks the AESBlock wrapper for all three key sizes.
# NIST SP 800-38A Appendix F checks the hand-written mode code (AES-128).
# CBC/CFB/OFB always use a zero IV in this project, so those tests swap in
# the SP 800-38A IV through monkeypatch instead of changing the code.
from binascii import unhexlify as h

import pytest

from aes_again.aes_block import AESBlock
from aes_again.modes import cbc, cfb, ctr, ecb, ofb

FIPS_PT = h('00112233445566778899aabbccddeeff')


@pytest.mark.parametrize('key,ct', [
    ('000102030405060708090a0b0c0d0e0f', '69c4e0d86a7b0430d8cdb78070b4c55a'),
    ('000102030405060708090a0b0c0d0e0f1011121314151617', 'dda97ca4864cdfe06eaf70a0ec0d7191'),
    ('000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f', '8ea2b7ca516745bfeafc49904b496089'),
])
def test_fips197_appendix_c(key, ct):
    blk = AESBlock(h(key))
    assert blk.encrypt_block(FIPS_PT) == h(ct)
    assert blk.decrypt_block(h(ct)) == FIPS_PT


KEY = h('2b7e151628aed2a6abf7158809cf4f3c')
IV = h('000102030405060708090a0b0c0d0e0f')
PT = h('6bc1bee22e409f96e93d7e117393172a'
       'ae2d8a571e03ac9c9eb76fac45af8e51'
       '30c81c46a35ce411e5fbc1191a0a52ef'
       'f69f2445df4f9b17ad2b417be66c3710')


def test_sp800_38a_ecb():
    ct = h('3ad77bb40d7a3660a89ecaf32466ef97'
           'f5d3d58503b9699de785895a96fdbaaf'
           '43b1cd7f598ece23881b00e3ed030688'
           '7b0c785e27e8ad3f8223207104725dd4')
    # ecb.encrypt always appends one padding block, so compare the first 64 bytes
    assert ecb.encrypt(KEY, PT)[:64] == ct


def test_sp800_38a_cbc(monkeypatch):
    monkeypatch.setattr(cbc, 'zero_iv', lambda: IV)
    ct = h('7649abac8119b246cee98e9b12e9197d'
           '5086cb9b507219ee95db113a917678b2'
           '73bed6b8e3c1743b7116e69e22229516'
           '3ff1caa1681fac09120eca307586e1a7')
    assert cbc.encrypt(KEY, PT)[:64] == ct


def test_sp800_38a_cfb128(monkeypatch):
    monkeypatch.setattr(cfb, 'zero_iv', lambda: IV)
    ct = h('3b3fd92eb72dad20333449f8e83cfb4a'
           'c8a64537a0b3a93fcde3cdad9f1ce58b'
           '26751f67a3cbb140b1808cf187a4f4df'
           'c04b05357c5d1c0eeac4c66f9ff7f2e6')
    assert cfb.encrypt(KEY, PT) == ct
    assert cfb.decrypt(KEY, ct) == PT


def test_sp800_38a_ofb(monkeypatch):
    monkeypatch.setattr(ofb, 'zero_iv', lambda: IV)
    ct = h('3b3fd92eb72dad20333449f8e83cfb4a'
           '7789508d16918f03f53c52dac54ed825'
           '9740051e9c5fecf64344f7a82260edcc'
           '304c6528f659c77866a510d9c1d6ae5e')
    assert ofb.encrypt(KEY, PT) == ct
    assert ofb.decrypt(KEY, ct) == PT


def test_sp800_38a_ctr():
    counter = 'f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff'
    ct = h('874d6191b620e3261bef6864990db6ce'
           '9806f66b7970fdff8617187bb9fffdff'
           '5ae4df3edbd5d35e5b4f09020db03eab'
           '1e031dda2fbe03d1792170a0f3009cee')
    assert ctr.encrypt(KEY, PT, counter) == ct
    assert ctr.decrypt(KEY, ct, counter) == PT
