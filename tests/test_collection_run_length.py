import pytest
from pyweb.collection_run_length import *

def test_encode(): assert encode_runs("aab") == (("a",2),("b",1))
def test_validate():
    with pytest.raises(ValueError): validate_runs([("a",True)])
    with pytest.raises(ValueError): validate_runs([("a",100001)])
def test_decode(): assert decode_runs([("a",2)]) == ("a","a")
def test_normalize(): assert normalize_runs([("a",1),("a",2)]) == (("a",3),)
def test_total(): assert run_total([("a",2),("b",3)]) == 5
def test_longest(): assert longest_run([("a",2),("b",3)]) == ("b",3)
def test_reverse(): assert reverse_runs([("a",2),("b",1)]) == (("b",1),("a",2))
def test_concat(): assert concat_runs([("a",1)],[("a",2)]) == (("a",3),)
def test_slice(): assert slice_runs([("a",3),("b",3)],2,4) == (("a",1),("b",1))
def test_at():
    assert run_at([("a",2),("b",3)],2) == "b"
    with pytest.raises(IndexError): run_at([],0)
