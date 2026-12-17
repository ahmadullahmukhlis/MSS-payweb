import pytest
import httpx
from pyweb import testing_httpx_request_contract as m
import httpx
def expected(**kw):return m.RequestContract("POST","/a",**kw)

def test_RequestContract():
    assert expected(body=b"x").body==b"x"

def test_validate_contract():
    with pytest.raises(ValueError):m.validate_contract(m.RequestContract("get","/a"))

def test_contract_mismatches():
    assert m.contract_mismatches(expected(body=b"x"),httpx.Request("POST","http://test/a",content=b"y"))==("body",)

def test_assert_contract():
    assert m.assert_contract(expected(),httpx.Request("POST","http://test/a"))

def test_validate_contracts():
    assert m.validate_contracts([expected()])==(expected(),)

def test_DetailedContractTransport():
    t=m.DetailedContractTransport([expected()]);assert t.report()["remaining"]==1

def test_verified_client():
    with m.verified_client([expected()]) as client:assert client.post("/a").status_code==200

def test_assert_no_outbound():
    with m.assert_no_outbound() as client:
        with pytest.raises(AssertionError):client.get("/a")

def test_remaining_contracts():
    assert m.remaining_contracts(m.DetailedContractTransport([expected()]))==(("POST","/a"),)

def test_assert_completed():
    assert m.assert_completed(m.DetailedContractTransport([]),[])
