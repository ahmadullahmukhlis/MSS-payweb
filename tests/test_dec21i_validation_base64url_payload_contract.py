from pyweb.validation_base64_payload import encode_unpadded, decode_unpadded, unpadded_valid, unpadded_text, unpadded_digest, unpadded_require_digest, unpadded_batch, unpadded_to_standard, standard_to_unpadded, unpadded_json

def test_encode_unpadded():
    assert encode_unpadded(b'a')=='YQ'


def test_decode_unpadded():
    assert decode_unpadded('YQ')==b'a'


def test_unpadded_valid():
    assert not unpadded_valid('YQ==')


def test_unpadded_text():
    assert unpadded_text('YQ')=='a'


def test_unpadded_digest():
    assert len(unpadded_digest('YQ'))==64


def test_unpadded_require_digest():
    assert unpadded_require_digest('YQ',unpadded_digest('YQ'))==b'a'


def test_unpadded_batch():
    assert unpadded_batch(['YQ','Yg'])==(b'a',b'b')


def test_unpadded_to_standard():
    assert unpadded_to_standard('YQ')=='YQ=='


def test_standard_to_unpadded():
    assert standard_to_unpadded('YQ==')=='YQ'


def test_unpadded_json():
    assert unpadded_json(encode_unpadded(b'{"a":1}'))=={'a':1}
