import pytest
from io import BytesIO
from pyweb import storage_private_download_response as m
class Store:
    def open_read(self,name):return BytesIO(b'abcdef')
def allowed(a,n):return a=='user'

def test_private_request_headers():
    assert m.private_request_headers([(b'range',b'bytes=0-1')])=={'range':'bytes=0-1'}

def test_private_request_method():
    assert m.private_request_method({'type':'http','method':'HEAD'})=='HEAD'

def test_private_snapshot_tag():
    assert m.private_snapshot_tag(b'a')!=m.private_snapshot_tag(b'b')

def test_private_attachment_response():
    r=m.private_attachment_response(b'abcdef','x.txt',headers={'Range':'bytes=1-2'});assert r.status_code==206 and r.body==b'bc' and r.headers['cache-control']=='private, no-store'

def test_private_conditional_download():
    r=m.private_conditional_download(Store(),'file',actor='user',authorize=allowed);assert r.body==b'abcdef'

def test_private_download_scope():
    r=m.private_download_scope(Store(),'file',{'type':'http','method':'HEAD'},actor='user',authorize=allowed);assert r.body==b'' and r.headers['content-length']=='6'

def test_private_verified_attachment():
    import hashlib
    r=m.private_verified_attachment(Store(),'file',hashlib.sha256(b'abcdef').hexdigest(),actor='user',authorize=allowed);assert r.status_code==200

def test_private_verified_scope():
    with pytest.raises(PermissionError):m.private_verified_scope(Store(),'file','x',{},actor='other',authorize=allowed)

def test_private_representation_metadata():
    assert m.private_representation_metadata(Store(),'file',actor='user',authorize=allowed)['bytes']==6

def test_private_attachment_check():
    assert m.private_attachment_check(m.private_attachment_response(b'a','x')).status_code==200
