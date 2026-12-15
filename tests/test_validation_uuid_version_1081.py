import pytest
from pyweb.validation import Validator

def test_uuid_version_rule():
    v=Validator({"key":"required|uuid_version:4"})
    assert v.passes({"key":"550e8400-e29b-41d4-a716-446655440000"})
    assert v.fails({"key":"550e8400-e29b-11d4-a716-446655440000"})
    assert v.fails({"key":"not-a-uuid"})
    with pytest.raises(ValueError):Validator({"key":"uuid_version:9"})
