import pytest
from pyweb.http_content_language_contract import *

def test_tag():
    assert language_tag("en-US")=="en-us"
    with pytest.raises(ValueError): language_tag("en_US")
def test_normalize(): assert normalize_languages(["EN","en"])==("en",)
def test_parse():
    assert parse_content_language("en, ps") == ("en","ps")
    with pytest.raises(ValueError): parse_content_language("en,\r\nps")
def test_format(): assert format_content_language(["en","ps"])=="en, ps"
def test_primary(): assert primary_language("en-GB")=="en"
def test_matches(): assert language_matches("en-US","en") and not language_matches("en","en-US")
def test_has(): assert has_language(["ps-AF"],"ps")
def test_union(): assert language_union(["en"],["EN","ps"])==("en","ps")
def test_intersection(): assert language_intersection(["en","ps"],["PS"])==("ps",)
def test_select(): assert select_language(["en-US","en"],["en"])=="en"
