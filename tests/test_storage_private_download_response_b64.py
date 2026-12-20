import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.filesystem import Storage
from pyweb.storage_private_download_response import private_download
@pytest.fixture
def disk(tmp_path):
    d=Storage(tmp_path);d.put('a',b'abc');return d
def response(d,**kw):return private_download(d,'a',1,lambda *a:True,**kw)
def run(d,**kw):
    app=FastAPI()
    @app.get('/')
    def get():return response(d,**kw)
    return TestClient(app).get('/')

def test_contract_1(disk):
    assert run(disk,max_bytes=3).content==b'abc'

def test_contract_2(disk):
    assert run(disk,max_bytes=3).headers['content-length']=='3'

def test_contract_3(disk):
    assert 'filename*=UTF-8' in run(disk,filename='résumé.pdf').headers['content-disposition']

def test_contract_4(disk):
    assert run(disk).headers['cache-control']=='private, no-store'

def test_contract_5(disk):
    with pytest.raises(ValueError):response(disk,max_bytes=2)

def test_contract_6(disk):
    with pytest.raises(ValueError):response(disk,filename='')

def test_contract_7(disk):
    with pytest.raises(ValueError):response(disk,filename='..')

def test_contract_8(disk):
    with pytest.raises(ValueError):response(disk,filename='a'+chr(127))

def test_contract_9(disk):
    with pytest.raises(PermissionError):private_download(disk,'missing',1,lambda *a:False,max_bytes=3)

def test_contract_10(disk):
    with pytest.raises(ValueError):response(disk,max_bytes=True)
