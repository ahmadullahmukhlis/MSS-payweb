from pyweb.contract_storage_chunk_layout import *

def test_contract_1():
    assert chunk_count(10,3)==4

def test_contract_2():
    assert chunk_bounds(10,3,3)==(9,10)

def test_contract_3():
    assert chunk_size(10,3,0)==3

def test_contract_4():
    assert chunk_index(10,3,7)==2

def test_contract_5():
    assert final_chunk_size(10,3)==1
