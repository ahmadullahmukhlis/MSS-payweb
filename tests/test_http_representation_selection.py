import pytest
from pyweb.http_representation_selection import Representation, select_representation, representation_headers
ROWS = [Representation("json-en", "application/json", "en"), Representation("html-ps", "text/html", "ps")]

def test_default_order():
    assert select_representation(ROWS) == ROWS[0]

def test_media():
    assert select_representation(ROWS, accept='text/html') == ROWS[1]

def test_language():
    assert select_representation(ROWS, language='ps') == ROWS[1]

def test_combined():
    assert select_representation(ROWS, accept='application/json', language='ps') is None

def test_explicit_rejection():
    assert select_representation(ROWS, accept='*/*;q=0') is None

def test_weighted():
    assert select_representation(ROWS, accept='text/html;q=0.9,application/json;q=0.1') == ROWS[1]

def test_duplicate_name():
    with pytest.raises(ValueError): select_representation([ROWS[0], ROWS[0]])

def test_bounded_inventory():
    with pytest.raises(ValueError): select_representation(ROWS, maximum=1)

def test_header_limit():
    with pytest.raises(ValueError): select_representation(ROWS, accept='x'*4097)

def test_vary_headers():
    assert representation_headers(ROWS[1]) == {'Content-Type':'text/html','Content-Language':'ps','Vary':'Accept, Accept-Language'}
