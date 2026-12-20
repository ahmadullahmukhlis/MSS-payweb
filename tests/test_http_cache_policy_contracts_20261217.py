import pytest
from pyweb.http_cache_policy import parse_directives

@pytest.mark.parametrize("value", ['private="unterminated','max-age=', 'public,', 'public, PUBLIC', 'no-cache\r\nX: bad', 'public,,private'])
def test_invalid_directives(value):
    with pytest.raises(ValueError):
        parse_directives(value)

def test_quoted_field_names():
    assert parse_directives('private="foo, bar", max-age=60') == {"private":"foo, bar","max-age":"60"}

def test_quoted_escape():
    assert parse_directives(r'example="a\"b"') == {"example":'a"b'}

def test_optional_whitespace():
    assert parse_directives(' max-age = 30 , no-store ') == {"max-age":"30","no-store":True}

def test_extension_token():
    assert parse_directives('x-custom! = value') == {"x-custom!":"value"}
