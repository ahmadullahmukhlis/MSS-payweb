import pytest
import io
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from pyweb.storage_stream_download_response import download_response
class Short(io.BytesIO):
    def read(self,n):return super().read(min(n,1))
class Disk:
    def __init__(self,data=b'abc'):self.data=data;self.calls=0
    def exists(self,n):return True
    def open_read(self,n):self.calls+=1;return Short(self.data)
def response(d,**kw):return download_response(d,'a',actor=1,authorize=lambda *a:True,**kw)
def run(d,**kw):
    app=FastAPI()
    @app.get('/')
    def get():return response(d,**kw)
    return TestClient(app).get('/')

def test_contract_1():
    assert run(Disk(),max_bytes=3).content==b'abc'

def test_contract_2():
    assert run(Disk(),chunk_size=1).headers['content-length']=='3'

def test_contract_3():
    assert run(Disk(),max_bytes=2).status_code==413

def test_contract_4():
    assert run(Disk(b''),max_bytes=0).content==b''

def test_contract_5():
    assert run(Disk(),max_bytes=0).status_code==413

def test_contract_6():
    assert run(Disk(),filename='a.txt').headers['content-disposition']=="attachment; filename*=UTF-8''a.txt"

def test_contract_7():
    with pytest.raises(ValueError):response(Disk(),filename='a/b')

def test_contract_8():
    with pytest.raises(ValueError):response(Disk(),max_bytes=64*1024*1024+1)

def test_contract_9():
    class Missing(Disk):
        def open_read(self,n):raise FileNotFoundError(n)
    assert run(Missing()).status_code==404

def test_contract_10():
    d=Disk()
    with pytest.raises(HTTPException):download_response(d,'a',actor=1,authorize=lambda *a:False)
    assert d.calls==0
