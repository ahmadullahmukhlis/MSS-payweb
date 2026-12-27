import pytest
from fastapi import HTTPException
from pyweb.folio_binding import integer_parameter,identifier_parameter,typed_resolver
@pytest.mark.parametrize("raw",["01","-0","+1","1.0","١","11",None])
def test_invalid_integer(raw):
    with pytest.raises(HTTPException) as exc:integer_parameter(minimum=-10,maximum=10)(raw)
    assert exc.value.status_code==404
def test_resolver():
    resolver=typed_resolver(integer_parameter(minimum=-5),lambda request,value:value)
    assert resolver(None,"-5")==-5
    assert resolver(None,"0")==0
def test_identifier():
    parser=identifier_parameter(minimum=2,maximum=8,lowercase=True)
    assert parser("a_b")=="a_b"
    for raw in ("A_b","a","a/b","abcdefghi"):
        with pytest.raises(HTTPException):parser(raw)
