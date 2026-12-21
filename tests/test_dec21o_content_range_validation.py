import pytest
from pyweb.content_range_validation import ByteContentRange as R

def test_contains(): assert R(1,3,5).contains(3) and not R(1,3,5).contains(True)
def test_complete(): assert R(0,4,5).is_complete()
def test_adjacent(): assert R(0,1,5).is_adjacent(R(2,3,5))
def test_intersection(): assert R(0,2,5).intersection(R(2,4,5)) == R(2,2,5)
def test_union():
    assert R(0,1,5).union(R(2,4,5)) == R(0,4,5)
    with pytest.raises(ValueError): R(0,0,5).union(R(2,4,5))
def test_split(): assert R(0,4,5).split(2) == (R(0,1,5),R(2,4,5))
def test_missing(): assert R(1,3,5).missing_ranges() == (R(0,0,5),R(4,4,5))
def test_length():
    assert R(0,1,5).validate_length(2) == R(0,1,5)
    with pytest.raises(ValueError): R(0,1,5).validate_length(1)
def test_extract(): assert R(1,2,4).extract(b"abcd") == b"bc"
def test_from_offset(): assert R.from_offset(1,2,4) == R(1,2,4)
