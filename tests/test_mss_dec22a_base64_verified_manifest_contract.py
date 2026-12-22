from pyweb import validation_base64_payload as m
import hashlib
import pytest
data=b'abc'
encoded='YWJj'
doc={'bytes':3,'sha256':hashlib.sha256(data).hexdigest()}

def test_payload_manifest():
    assert m.payload_manifest(encoded)==doc

def test_payload_validate_manifest():
    assert m.payload_validate_manifest(doc)==doc

def test_payload_require_manifest():
    assert m.payload_require_manifest(encoded,doc)==data

def test_payload_encode_document():
    assert m.payload_encode_document(data)['manifest']==doc

def test_payload_decode_document():
    assert m.payload_decode_document(m.payload_encode_document(data))==data

def test_payload_document_batch():
    assert m.payload_document_batch([m.payload_encode_document(data)])==(data,)

def test_payload_document_text():
    assert m.payload_document_text(m.payload_encode_document(data))=='abc'

def test_payload_document_json():
    assert m.payload_document_json(m.payload_encode_document(b'{"a":1}'))=={'a':1}

def test_payload_document_report():
    assert m.payload_document_report([m.payload_encode_document(data)])=={'count':1,'bytes':3}

def test_payload_document_transcode():
    assert m.payload_document_transcode(m.payload_encode_document(data),urlsafe=True)['urlsafe']

def test_tampering():
    row=m.payload_encode_document(data);row['value']='YmFk'
    with pytest.raises(ValueError): m.payload_decode_document(row)
