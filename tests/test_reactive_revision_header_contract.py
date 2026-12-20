import pytest
from fastapi import HTTPException
from pyweb.reactive_revision_header_contract import revision_tag,require_revision_header
def status(values,actual=1):
    with pytest.raises(HTTPException) as e: require_revision_header(values,actual)
    return e.value.status_code

def test_format():
    assert revision_tag(1)=='"rev-1"'

def test_matching():
    assert require_revision_header(['"rev-1"'],1)==2

def test_zero_revision():
    assert require_revision_header(['"rev-0"'],0)==1

def test_missing():
    assert status([])==428

def test_duplicate():
    assert status(['"rev-1"','"rev-1"'])==400

def test_weak_tag():
    assert status(['W/"rev-1"'])==400

def test_wildcard():
    assert status(['*'])==400

def test_leading_zero():
    assert status(['"rev-01"'])==400

def test_stale_revision():
    assert status(['"rev-0"'])==409

def test_boolean_rejected():
    with pytest.raises(ValueError): revision_tag(True)
