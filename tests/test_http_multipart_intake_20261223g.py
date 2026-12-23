import asyncio
import pytest
from io import BytesIO
from starlette.datastructures import FormData,UploadFile,Headers
from pyweb import http_multipart_intake as m
def upload(raw=b'abc'):return UploadFile(BytesIO(raw),filename='file.txt',headers=Headers({'content-type':'text/plain'}))

def test_multipart_policy():
    with pytest.raises(ValueError):m.multipart_policy(text=['a'],files=['a'])

def test_multipart_content_type():
    assert m.multipart_content_type(Headers({'content-type':'multipart/form-data; boundary=x'})).startswith('multipart')

def test_multipart_fields():
    with pytest.raises(ValueError):m.multipart_fields(FormData([('name','a'),('name','b')]),m.multipart_policy(text=['name']))

def test_multipart_filename():
    assert m.multipart_filename(upload())=='file.txt'

def test_multipart_media_type():
    assert m.multipart_media_type(upload(),['text/plain'])=='text/plain'

def test_multipart_file_snapshot():
    assert asyncio.run(m.multipart_file_snapshot(upload()))['bytes']==3

def test_multipart_file_snapshots():
    r=asyncio.run(m.multipart_file_snapshots({'file':upload()},m.multipart_policy(files=['file'])));assert r['file']['data']==b'abc'

def test_multipart_open():
    from unittest.mock import Mock
    req=Mock();req.headers=Headers({'content-type':'multipart/form-data; boundary=x'});assert hasattr(m.multipart_open(req,m.multipart_policy()),'__aenter__')

def test_multipart_snapshot_request():
    from contextlib import asynccontextmanager
    class R:
        headers=Headers({'content-type':'multipart/form-data; boundary=x'})
        @asynccontextmanager
        async def form(self,**options):yield FormData([('name','A'),('file',upload())])
    r=asyncio.run(m.multipart_snapshot_request(R(),m.multipart_policy(text=['name'],files=['file'])));assert r['text']=={'name':'A'} and r['files']['file']['bytes']==3

def test_multipart_dependency():
    assert callable(m.multipart_dependency(m.multipart_policy()))
