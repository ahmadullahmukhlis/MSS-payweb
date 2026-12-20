from pyweb.contract_storage_digest_tools import *
import hashlib

def test_contract_1():
    assert sha256_hex(b'')==hashlib.sha256(b'').hexdigest()

def test_contract_2():
    assert sha512_hex(b'x')==hashlib.sha512(b'x').hexdigest()

def test_contract_3():
    assert verify_sha256(b'x',hashlib.sha256(b'x').hexdigest())

def test_contract_4():
    assert digest_chunks([b'a',b'b'],2)==hashlib.sha256(b'ab').hexdigest()

def test_contract_5():
    assert byte_summary(b'a')['bytes']==1
