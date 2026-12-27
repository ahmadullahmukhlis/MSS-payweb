import pytest
from pyweb.http_json_sequence import *
def test_decode():
    assert decode_sequence(encode_sequence([1,2]))==(1,2)
def test_validation():
    with pytest.raises(ValueError):validated_sequence([1],lambda v:False)
def test_response():
    assert validated_sequence_response([1],lambda v:True).body==encode_sequence([1])
def test_dependency():
    assert callable(validated_sequence_dependency(lambda v:True))
def test_budget():
    with pytest.raises(ValueError):decode_sequence(encode_sequence([1,2]),SequenceLimits(max_records=1))
