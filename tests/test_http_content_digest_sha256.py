from pyweb.http_content_digest_sha256 import *

def test_digest_bytes():
    assert digest_bytes(b'') == hashlib.sha256(b'').digest()


def test_digest_base64():
    assert digest_base64(b'') == base64.b64encode(hashlib.sha256(b'').digest()).decode('ascii')


def test_digest_header():
    assert digest_header(b'') == 'sha-256=:'+base64.b64encode(hashlib.sha256(b'').digest()).decode('ascii')+':'


def test_digest_parse():
    assert digest_parse(digest_header(b'')) == hashlib.sha256(b'').digest()


def test_digest_matches():
    assert digest_matches(b'x',digest_header(b'y')) == False


def test_digest_require():
    assert digest_require(b'x',digest_header(b'x')) == b'x'


def test_digest_stream():
    assert digest_stream([b'a',b'b']) == hashlib.sha256(b'ab').digest()


def test_digest_stream_header():
    assert digest_stream_header([b'a',b'b']) == digest_header(b'ab')


def test_digest_stream_matches():
    assert digest_stream_matches([b'a',b'b'],digest_header(b'ab')) == True


def test_digest_response_headers():
    assert digest_response_headers(b'x') == {'Content-Digest':digest_header(b'x'),'Content-Length':'1'}
