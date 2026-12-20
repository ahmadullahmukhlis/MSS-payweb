from pyweb.contract_storage_checkpoint import *

def test_contract_1():
    assert uploaded_bytes(10,[(0,3),(5,8)])==6

def test_contract_2():
    assert missing_ranges(10,[(0,3),(5,8)])==((3,5),(8,10))

def test_contract_3():
    assert upload_complete(10,[(0,5),(5,10)])

def test_contract_4():
    assert resume_offset(10,[(0,3)])==3

def test_contract_5():
    assert upload_progress(10,[(0,5)])==.5
