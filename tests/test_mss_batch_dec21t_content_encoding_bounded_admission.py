from pyweb import http_content_encoding_policy as m
import pytest
data=b'hello world'

def test_encoding_count():
    assert m.encoding_count('gzip,br')==2

def test_encoding_contains():
    assert m.encoding_contains('GZIP','gzip')

def test_encoding_unique():
    assert m.encoding_unique('gzip,br')==('gzip','br')

def test_encoding_require_depth():
    assert m.encoding_require_depth('gzip',1)==('gzip',)

def test_encoding_from_asgi_headers():
    assert m.encoding_from_asgi_headers([(b'Content-Encoding',b'gzip')])==('gzip',)

def test_gzip_size_report():
    assert m.gzip_size_report(data)['original']==11

def test_encode_body():
    assert m.encode_body(data,'identity')==data

def test_decode_gzip_chain():
    assert m.decode_gzip_chain(m.gzip_encode(m.gzip_encode(data)),'gzip,gzip')==data

def test_decoded_digest():
    assert m.decoded_digest(m.gzip_encode(data),'gzip')==m.decoded_digest(data,'identity')

def test_decode_body_report():
    assert m.decode_body_report(m.gzip_encode(data),'gzip')['decoded_bytes']==11
