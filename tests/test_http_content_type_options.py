import pytest
from pyweb.http_content_type_options import *

def test_parse(): assert parse_options(" NOSNIFF ")=="nosniff"
def test_valid(): assert not valid_options("nosniff,nosniff")
def test_values(): assert option_values({"x-content-type-options":"nosniff"})==("nosniff",)
def test_has(): assert has_nosniff(options_header())
def test_require():
    with pytest.raises(ValueError): require_nosniff({})
def test_remove(): assert remove_options({HEADER:"bad","Other":"1"})=={"Other":"1"}
def test_set(): assert set_nosniff({HEADER:"bad"})==options_header()
def test_header(): assert options_header()=={"X-Content-Type-Options":"nosniff"}
def test_report(): assert options_report({HEADER:"nosniff",HEADER.lower():"nosniff"})=={"present":True,"duplicate":True,"valid":False}
def test_enforce():
    assert enforce_options({},enabled=False)=={}
    assert enforce_options({})==options_header()
