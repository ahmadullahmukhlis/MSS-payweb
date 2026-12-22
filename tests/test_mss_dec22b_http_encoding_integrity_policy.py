from pyweb import http_content_encoding_policy as m
import hashlib
raw=b'hello'*100

def test_encoded_representation_manifest():
    assert m.encoded_representation_manifest(raw,'identity')['decoded_bytes']==500

def test_encoded_manifest_validate():
    assert m.encoded_manifest_validate(m.encoded_representation_manifest(raw,'identity'))['encoding']=='identity'

def test_encoded_manifest_decode():
    assert m.encoded_manifest_decode(raw,m.encoded_representation_manifest(raw,'identity'))==raw

def test_encoded_manifest_encode():
    assert m.encoded_manifest_encode(raw,'gzip')[1]['decoded_bytes']==500

def test_encoded_ratio():
    assert m.encoded_ratio(m.encoded_representation_manifest(raw,'identity'))==1

def test_encoded_require_ratio():
    assert m.encoded_require_ratio(m.encoded_representation_manifest(raw,'identity'),1)['encoding']=='identity'

def test_encoded_ratio_decode():
    assert m.encoded_ratio_decode(raw,m.encoded_representation_manifest(raw,'identity'),maximum_ratio=1)==raw

def test_encoded_manifest_headers():
    assert m.encoded_manifest_headers(m.encoded_representation_manifest(raw,'identity'))['Content-Length']=='500'

def test_encoded_negotiated_manifest():
    assert m.encoded_negotiated_manifest(raw,'gzip')[1]['encoding']=='gzip'

def test_encoded_manifest_reencode():
    assert m.encoded_manifest_reencode(raw,m.encoded_representation_manifest(raw,'identity'),'gzip')[1]['encoding']=='gzip'
