import pytest
from pyweb.http_content_range_contract import *

def test_parse():
    assert parse_content_range("bytes 0-9/20")==ContentRange(0,9,20)
    with pytest.raises(ValueError): parse_content_range("bytes 0-20/20")
def test_format(): assert format_content_range(ContentRange(0,9,None))=="bytes 0-9/*"
def test_length(): assert range_length(ContentRange(2,5,6))==4
def test_payload():
    with pytest.raises(ValueError): validate_payload_length(ContentRange(0,4,5),4)
def test_complete(): assert range_complete(ContentRange(0,4,5))
def test_remaining(): assert range_remaining(ContentRange(1,3,5))==1
def test_offset(): assert resume_offset(ContentRange(1,3,5))==4
def test_resume():
    with pytest.raises(ValueError): validate_resume(ContentRange(1,3,5),0)
def test_join(): assert join_ranges(ContentRange(0,1,4),ContentRange(2,3,4))==ContentRange(0,3,4)
def test_unsatisfied(): assert format_content_range(unsatisfied_range(0))=="bytes */0"
