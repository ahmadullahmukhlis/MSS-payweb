from pyweb.reactive_revision_header_contract import *
import pytest
from starlette.responses import Response

def test_parse_revision_tag():
    assert parse_revision_tag('"rev-12"')==12

def test_revision_header_values():
    assert revision_header_values([(b"If-Match",b'"rev-1"')])==('"rev-1"',)

def test_revision_matches():
    assert revision_matches('"rev-2"',2)

def test_revision_next():
    assert revision_next(5)==6

def test_revision_response_headers():
    assert revision_response_headers(1)["ETag"]=='"rev-1"'

def test_attach_revision():
    assert attach_revision(Response(),3).headers["etag"]=='"rev-3"'

def test_revision_conflict_response():
    assert revision_conflict_response(3).status_code==412

def test_revision_scope_require():
    assert revision_scope_require({"headers":[(b"if-match",b'"rev-3"')]},3) is not False

def test_revision_inventory():
    assert revision_inventory(['"rev-1"','"rev-2"'])==(1,2)

def test_revision_compare():
    assert revision_compare('"rev-2"','"rev-3"')==-1
