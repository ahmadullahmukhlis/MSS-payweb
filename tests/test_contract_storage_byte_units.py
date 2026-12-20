from pyweb.contract_storage_byte_units import *

def test_contract_1():
    assert kibibytes(1024)==1

def test_contract_2():
    assert mebibytes(1048576)==1

def test_contract_3():
    assert gibibytes(1073741824)==1

def test_contract_4():
    assert bytes_from_blocks(3,4)==12

def test_contract_5():
    assert required_blocks(10,3)==4
