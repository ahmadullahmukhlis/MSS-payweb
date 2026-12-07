from urllib.parse import urlsplit, parse_qsl, urlencode
import pytest
from fastapi import Depends, Response
from fastapi.testclient import TestClient
from pyweb import Application
from pyweb.signed_urls import SignedURLs

KEY=b'k'*32


def test_temporary_link_query_and_scope(monkeypatch):
    monkeypatch.setattr('pyweb.security.time.time',lambda:100)
    urls=SignedURLs(KEY,scope='reports')
    link=urls.temporary('/download/42',{'name':'سلام دنیا','format':'pdf'},ttl=60)
    parsed=urlsplit(link)
    assert urls.verify(parsed.path,parsed.query)=={'name':'سلام دنیا','format':'pdf'}
    assert urls.verify(parsed.path,urlencode(list(reversed(parse_qsl(parsed.query)))))['format']=='pdf'
    with pytest.raises(ValueError):SignedURLs(KEY,scope='other').verify(parsed.path,parsed.query)
    with pytest.raises(ValueError):SignedURLs(b'z'*32,scope='reports').verify(parsed.path,parsed.query)
    monkeypatch.setattr('pyweb.security.time.time',lambda:160)
    with pytest.raises(ValueError):urls.verify(parsed.path,parsed.query)


def test_query_tampering_replay_to_other_path():
    urls=SignedURLs(KEY,scope='reports')
    parsed=urlsplit(urls.temporary('/download/42',{'format':'pdf'}))
    for query in (parsed.query+'&admin=true',parsed.query+'&format=pdf',
                  parsed.query+'&signature=bad',parsed.query.replace('format=pdf','format=csv'),
                  parsed.query+'&bad=%ZZ'):
        with pytest.raises(ValueError):urls.verify(parsed.path,query)
    with pytest.raises(ValueError):urls.verify('/download/43',parsed.query)
    with pytest.raises(ValueError):urls.verify(parsed.path,parsed.query,method='POST')


def test_invalid_generation():
    urls=SignedURLs(KEY,scope='reports',max_ttl=60)
    for path in ('https://example.org/x','//example.org/x','/a/../x','/a%2fb','/x?y=1','/a//b'):
        with pytest.raises(ValueError):urls.temporary(path,ttl=30)
    for ttl in (0,61,True):
        with pytest.raises(ValueError):urls.temporary('/x',ttl=ttl)
    with pytest.raises(ValueError):urls.temporary('/x',{'signature':'bad'},ttl=30)
    with pytest.raises(ValueError):urls.temporary('/x',{'a':'\n'},ttl=30)
    with pytest.raises(ValueError):SignedURLs(b'x',scope='reports')


def test_fastapi_dependency():
    urls=SignedURLs(KEY,scope='reports')
    app=Application()
    @app.get('/download/{id}')
    def download(id:int,response:Response,params=Depends(urls.require)):
        response.headers['Cache-Control']='no-store'
        return {'id':id,'format':params['format']}
    with TestClient(app) as client:
        link=urls.temporary('/download/42',{'format':'pdf'})
        assert client.get(link).json()=={'id':42,'format':'pdf'}
        assert client.get('/download/42').status_code==403
        assert client.get(link.replace('/42','/43')).status_code==403
        assert client.get(link.replace('/42','/%34%32')).status_code==403
