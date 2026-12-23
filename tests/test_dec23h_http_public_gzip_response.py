import gzip
import pytest
from pyweb.http_public_gzip_response import *
DATA=b"a"*1000
def test_budget():
    assert public_encoding_budget(DATA,1000)==1000
    with pytest.raises(ValueError): public_encoding_budget(DATA,10)
def test_media():
    assert public_encoding_media_type("text/plain")=="text/plain"
    with pytest.raises(ValueError): public_encoding_media_type("text/event-stream")
def test_gzip():
    assert gzip.decompress(public_encoding_gzip(DATA))==DATA
def test_variants():
    assert public_encoding_variants(DATA)["identity"]==DATA
def test_select():
    assert public_encoding_select("gzip",public_encoding_variants(DATA))=="gzip"
    assert public_encoding_select(None,public_encoding_variants(DATA))=="identity"
def test_cache():
    assert public_encoding_cache_control(300)=="public, max-age=300"
def test_headers():
    assert public_encoding_headers("gzip",b"x")["Content-Encoding"]=="gzip"
def test_plan():
    g=public_encoding_plan(DATA,"gzip")
    i=public_encoding_plan(DATA,None)
    assert g["headers"]["ETag"]!=i["headers"]["ETag"]
    assert public_encoding_plan(DATA,"gzip",request_headers={"If-None-Match":g["headers"]["ETag"]})["status"]==304
    assert public_encoding_plan(DATA,"gzip;q=0, identity;q=0")["status"]==406
def test_response():
    with pytest.raises(PermissionError): public_encoded_response(DATA,"gzip")
    r=public_encoded_response(DATA,"gzip",confirmed_public=True,method="HEAD")
    assert r.body==b"" and int(r.headers["content-length"])>0
def test_scope():
    with pytest.raises(PermissionError): public_encoding_scope(DATA,{"type":"http","method":"GET","headers":[(b"cookie",b"token=x")]},confirmed_public=True)
    r=public_encoding_scope(DATA,{"type":"http","method":"GET","headers":[(b"accept-encoding",b"gzip")]},confirmed_public=True)
    assert gzip.decompress(r.body)==DATA
