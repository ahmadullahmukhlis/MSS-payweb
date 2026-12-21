from pyweb.validation_base64_payload import encode_payload,valid_payload,payload_size,payload_digest,verify_payload,decode_text,encode_text,transcode_payload,decode_batch,require_payload_size

def test_encode_payload():
    assert encode_payload(b'abc')=='YWJj'

def test_valid_payload():
    assert not valid_payload('YQ')

def test_payload_size():
    assert payload_size('YQ==')==1

def test_payload_digest():
    assert payload_digest('YQ==')==__import__('hashlib').sha256(b'a').hexdigest()

def test_verify_payload():
    assert verify_payload('YQ==',__import__('hashlib').sha256(b'a').hexdigest())

def test_decode_text():
    assert decode_text('aGk=')=='hi'

def test_encode_text():
    assert encode_text('hi')=='aGk='

def test_transcode_payload():
    assert transcode_payload('/w==')=='_w=='

def test_decode_batch():
    assert decode_batch(['YQ==','Yg=='])==(b'a',b'b')

def test_require_payload_size():
    assert require_payload_size('YQ==',minimum=1)==b'a'
