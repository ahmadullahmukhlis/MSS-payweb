import pytest
from pyweb.collection_bounded_zip import *
def test_strict():
    assert zip_strict([1],[2])==((1,2),)
    with pytest.raises(ValueError): zip_strict([1],[])
def test_shortest(): assert zip_shortest([1,2],[3])==((1,3),)
def test_padded(): assert zip_padded([1,2],[3])==((1,3),(2,None))
def test_unzip(): assert unzip_pairs([(1,2)])==((1,),(2,))
def test_map(): assert zip_map([1],[2],lambda a,b:a+b)==(3,)
def test_equal(): assert zip_equal([1],[1])
def test_mismatch(): assert zip_mismatches([1,2],[1,3])==(1,)
def test_dict():
    assert zip_dict(["a"],[1])=={"a":1}
    with pytest.raises(ValueError): zip_dict(["a","a"],[1,2])
def test_filter(): assert zip_filter([1,2],[2,1],lambda a,b:a<b)==((1,2),)
def test_indexed(): assert zip_indexed([1],[2])==((0,1,2),)
