import pytest
import httpx
from pyweb import testing_httpx_request_contract as m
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


def test_verified_client_enforces_detailed_request_fields():
    row=expected(headers=(("X-Key","a"),),query=(("q","1"),("q","2")),
                 body=b"hello",response_json={"ok":True})
    transport=m.DetailedContractTransport([row])
    with httpx.Client(transport=transport,base_url="http://test") as client:
        with pytest.raises(AssertionError,match="headers"):
            client.post("/a?q=1&q=2",content=b"hello")
        with pytest.raises(AssertionError,match="query"):
            client.post("/a?q=2&q=1",headers={"X-Key":"a"},content=b"hello")
        with pytest.raises(AssertionError,match="body"):
            client.post("/a?q=1&q=2",headers={"X-Key":"a"},content=b"wrong")
        assert transport.report()=={"completed":(),"remaining":1}
        assert client.post("/a?q=1&q=2",headers={"X-Key":"a"},content=b"hello").json()=={"ok":True}
    assert m.assert_completed(transport,[("POST","/a")])

@pytest.mark.parametrize("options",[
    {"headers":{"X-Key":"a"}},{"headers":(("X-Key",),)},
    {"headers":(("X-Key",1),)},{"query":(("q",1),)},
    {"body":"hello"},{"match_json":1}])
def test_detailed_invalid_contract_rejected(options):
    with pytest.raises(ValueError):m.DetailedContractTransport([expected(**options)])

def test_detailed_json_match_is_not_ignored():
    with m.verified_client([expected(match_json=True,request_json={"x":1})]) as client:
        with pytest.raises(AssertionError,match="json"):
            client.post("/a",json={"x":True})
        assert client.post("/a",json={"x":1}).status_code==200
