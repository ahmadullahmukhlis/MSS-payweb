from pyweb import http_content_length_policy as m
import hashlib,pytest,asyncio
headers=[(b'content-length',b'3')]
raw=b'abc'
def manifest():return {'length':3,'chunks':1,'sha256':hashlib.sha256(raw).hexdigest()}

def test_body_manifest_validate():
    assert m.body_manifest_validate(manifest())==manifest()

def test_body_manifest_verify():
    assert m.body_manifest_verify([raw],manifest())==manifest()

def test_body_manifest_collect():
    assert m.body_manifest_collect([raw],manifest())==raw

def test_framed_manifest():
    assert m.framed_manifest(headers,[raw])==manifest()

def test_framed_manifest_require():
    assert m.framed_manifest_require(headers,[raw],manifest())==manifest()

def test_body_sha256():
    assert m.body_sha256(raw)==manifest()['sha256']

def test_body_require_digest():
    assert m.body_require_digest(raw,manifest()['sha256'])==raw

def test_framed_body_require_digest():
    assert m.framed_body_require_digest({'headers':headers},raw,manifest()['sha256'])==raw

def test_body_manifest_report():
    assert m.body_manifest_report(raw)['length']==3

def test_collect_framed_verified_body():
    assert asyncio.run(_collect())==raw

async def _collect():
    async def receive():return {'type':'http.request','body':raw}
    return await m.collect_framed_verified_body({'headers':headers},receive,manifest()['sha256'])
