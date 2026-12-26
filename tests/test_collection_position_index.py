import pytest
from pyweb.collection_position_index import PositionIndex
def idx(): return PositionIndex("abaca")
def test_positions(): assert idx().positions("a")==(0,2,4)
def test_first(): assert idx().first("b")==1
def test_last(): assert idx().last("a")==4
def test_count(): assert idx().count("z")==0
def test_next(): assert idx().next("a",1)==2
def test_previous(): assert idx().previous("a",3)==2
def test_between():
    assert idx().between("a",1,4)==(2,)
    with pytest.raises(ValueError): idx().between("a",4,1)
def test_gaps(): assert idx().gaps("a")== (2,2)
def test_repeated(): assert idx().repeated()==("a",)
def test_singletons(): assert idx().singletons()==("b","c")
