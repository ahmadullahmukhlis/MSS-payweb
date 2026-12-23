import pytest
from urllib.parse import urlsplit,parse_qsl,urlencode
from pyweb.signed_url_keyring import *
A=b"a"*32
B=b"b"*32
def test_key_id():
    assert signing_key_id("v1")=="v1"
    with pytest.raises(ValueError):signing_key_id("v.1")
def test_inventory():
    assert dict(signing_key_inventory({"a":A}))=={"a":A}
    with pytest.raises(ValueError):signing_key_inventory({"a":A,"b":A})
def test_parts():
    assert signed_token_parts("a.example")==("a","example")
def test_sign():
    ring=RotatingSigner({"a":A},active="a")
    assert ring.sign({"id":1}).startswith("a.")
def test_verify():
    ring=RotatingSigner({"a":A},active="a")
    assert ring.verify(ring.sign("value"))=="value"
    with pytest.raises(ValueError):ring.verify("b."+ring.sign("value").split(".",1)[1])
def test_catalog():
    assert RotatingSigner({"a":A},active="a").catalog()=={"active":"a","accepted":("a",)}
def test_rotate():
    old=RotatingSigner({"a":A},active="a")
    new=old.rotate("b",B)
    assert new.verify(old.sign(3))==3
    assert new.catalog()["active"]=="b"
def test_retire():
    old=RotatingSigner({"a":A},active="a")
    new=old.rotate("b",B).retire("a")
    with pytest.raises(ValueError):new.verify(old.sign(3))
    with pytest.raises(ValueError):new.retire("b")
def test_url_rotation():
    old=RotatingSignedURLs(RotatingSigner({"a":A},active="a"),scope="orders")
    link=old.temporary("/orders",{"id":"1"})
    new=old.with_keyring(old.signer.rotate("b",B))
    assert new.verify_url(link)=={"id":"1"}
    assert not new.valid(link,method="POST")
    with pytest.raises(ValueError):new.verify_active(link)
    assert new.verify_active(new.temporary("/orders",{"id":"2"}))=={"id":"2"}
def test_dependency():
    from fastapi import FastAPI,Depends
    from fastapi.testclient import TestClient
    signer=RotatingSignedURLs(RotatingSigner({"a":A},active="a"),scope="orders")
    app=FastAPI()
    @app.get("/orders")
    def orders(data=Depends(signer.require)):return data
    client=TestClient(app)
    assert client.get(signer.temporary("/orders",{"id":"1"})).json()=={"id":"1"}
    assert client.get("/orders").status_code==403
