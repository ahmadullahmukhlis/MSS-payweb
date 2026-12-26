from fractions import Fraction
import pytest
from pyweb.collection_frequency_index import FrequencyIndex

def index(): return FrequencyIndex("aaabbc")
def test_total(): assert index().total()==6
def test_distinct(): assert index().distinct()==3
def test_count(): assert index().count("z")==0
def test_proportion(): assert index().proportion("a")==Fraction(1,2)
def test_common(): assert index().most_common(2)==(("a",3),("b",2))
def test_modes(): assert FrequencyIndex("aabb").modes()==("a","b")
def test_unique(): assert index().unique()==("c",)
def test_repeated(): assert index().repeated()==("a","b")
def test_threshold():
    assert index().at_least(3)==("a",)
    with pytest.raises(ValueError): index().at_least(0)
def test_histogram(): assert index().histogram()=={1:1,2:1,3:1}
