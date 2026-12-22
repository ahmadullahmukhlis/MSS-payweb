import base64
import hashlib
import hmac
import re

def digest_bytes(body):
    return hashlib.sha256(body).digest()


def digest_base64(body):
    return base64.b64encode(digest_bytes(body)).decode('ascii')


def digest_header(body):
    return 'sha-256=:'+digest_base64(body)+':'


def digest_parse(header):
    match=re.fullmatch(r'sha-256=:([A-Za-z0-9+/]{43}=):',header)
    if not match: raise ValueError('Expected single SHA-256 digest')
    raw=base64.b64decode(match[1],validate=True)
    if base64.b64encode(raw).decode('ascii')!=match[1]: raise ValueError('Noncanonical digest')
    return raw


def digest_matches(body,header):
    try: return hmac.compare_digest(digest_bytes(body),digest_parse(header))
    except ValueError: return False


def digest_require(body,header):
    if not digest_matches(body,header): raise ValueError('Content digest mismatch')
    return body


def digest_stream(chunks):
    hasher=hashlib.sha256()
    for chunk in chunks: hasher.update(chunk)
    return hasher.digest()


def digest_stream_header(chunks):
    return 'sha-256=:'+base64.b64encode(digest_stream(chunks)).decode('ascii')+':'


def digest_stream_matches(chunks,header):
    try: expected=digest_parse(header)
    except ValueError: return False
    return hmac.compare_digest(digest_stream(chunks),expected)


def digest_response_headers(body):
    return {'Content-Digest':digest_header(body),'Content-Length':str(len(body))}
