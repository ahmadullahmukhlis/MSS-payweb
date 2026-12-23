import pytest
from pyweb import http_idempotent_endpoint as m
from contextlib import contextmanager
from unittest.mock import Mock

def test_endpoint_key():
    from starlette.datastructures import Headers
    assert m.endpoint_key(Headers({'Idempotency-Key':'key1'}))=='key1'

def test_endpoint_principal():
    assert m.endpoint_principal({'id':1},lambda a:str(a['id']))=='1'

def test_endpoint_fingerprint():
    from starlette.requests import Request
    r=Request({'type':'http','method':'POST','path':'/x','query_string':b'a=1','headers':[]});assert len(m.endpoint_fingerprint(r,{},'u'))==64

def test_endpoint_result():
    assert m.endpoint_result(201,{'id':1})['status']==201

def test_endpoint_response():
    assert m.endpoint_response({'status':201,'body':{}},True).headers['idempotency-replayed']=='true'

def test_endpoint_authorize():
    with pytest.raises(PermissionError):m.endpoint_authorize('u',{},lambda *a:False)

def test_endpoint_execute():
    with pytest.raises(PermissionError):m.endpoint_execute(None,'u',{},principal='u',key='k',digest='a'*64,authorize=lambda *a:False,operation=lambda *a:{})

def test_endpoint_handle():
    import asyncio
    from fastapi import Request,HTTPException
    r=Request({'type':'http','method':'POST','path':'/x','headers':[]})
    with pytest.raises(HTTPException) as e:asyncio.run(m.endpoint_handle(r,None,db=None,principal_for=lambda a:'x',authorize=lambda *a:True,operation=lambda *a:{}))
    assert e.value.status_code==401

def test_endpoint_handler():
    assert callable(m.endpoint_handler(None,lambda:1,principal_for=str,authorize=lambda *a:True,operation=lambda *a:{}))

def test_idempotent_router():
    r=m.idempotent_router('/items',None,lambda:1,principal_for=str,authorize=lambda *a:True,operation=lambda *a:{});assert r.routes[0].methods=={'POST'}
