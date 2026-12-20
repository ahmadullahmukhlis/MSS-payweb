import pytest
from pyweb.http_basic_challenge import basic_challenge
def test_challenge():
    assert basic_challenge("api")=='Basic realm="api", charset="UTF-8"'
    assert basic_challenge("api",utf8=False)=='Basic realm="api"'
    assert '\\"' in basic_challenge('a"b')
    with pytest.raises(ValueError): basic_challenge("")
    with pytest.raises(ValueError): basic_challenge("a\n")
