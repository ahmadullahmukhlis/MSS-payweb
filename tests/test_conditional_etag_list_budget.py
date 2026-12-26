import pytest
from pyweb.http_conditional import parse_etags,if_match

def test_valid_tags_and_quoted_commas():
    assert parse_etags('"a,b", W/"c"')==('"a,b"','W/"c"')
    assert parse_etags("*")==("*",)
    assert if_match('"a,b"','"a,b"')

def test_limits():
    with pytest.raises(ValueError):parse_etags('"'+("x"*8192)+'"')
    with pytest.raises(ValueError):parse_etags(",".join(['"a"']*129))
    assert len(parse_etags(",".join(['"a"']*128)))==128
