import io
import pytest
from pyweb.storage_atomic_json_document import JsonDocuments,document_bytes,document_decode

class ShortRead(io.BytesIO):
    def read(self,size):
        return super().read(min(2,size))

class Storage:
    def __init__(self,raw=b""):
        self.raw=raw
        self.writes=0
    def open_read(self,name):
        return ShortRead(self.raw)
    def put_stream(self,name,chunks,**options):
        self.writes+=1
        self.raw=b"".join(chunks)
        return name

def test_short_reads_collect_complete_document():
    storage=Storage(b'{"a":123}')
    assert JsonDocuments(storage).get("x")=={"a":123}

def test_oversized_document_does_not_write():
    storage=Storage()
    with pytest.raises(ValueError):
        JsonDocuments(storage,max_bytes=10).put("x",{"a":"x"*100})
    assert storage.writes==0

def test_unicode_uses_encoded_byte_budget():
    assert document_bytes("é",maximum=4)=='"é"'.encode("utf-8")
    with pytest.raises(ValueError):
        document_bytes("é",maximum=3)

def test_exact_limit_and_overflow_on_read():
    raw=b'{"a":1}'
    assert JsonDocuments(Storage(raw),max_bytes=len(raw)).get("x")=={"a":1}
    with pytest.raises(ValueError):
        JsonDocuments(Storage(raw),max_bytes=len(raw)-1).get("x")

@pytest.mark.parametrize("raw",[b'{"x":1,"x":2}',b'1e999',b'NaN',b'['*2000+b']'*2000])
def test_strict_decoding(raw):
    with pytest.raises(ValueError):
        document_decode(raw)

def test_canonical_order_and_noncanonical_storage_order():
    assert document_bytes({"b":1,"a":2})==b'{"a":2,"b":1}'
    storage=Storage()
    JsonDocuments(storage).put("x",{"b":1,"a":2})
    assert storage.raw==b'{"b":1,"a":2}'
