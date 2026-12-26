import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.scout_sqlite_model_search import SQLiteModelSearch
from pyweb.scout_signed_search_pages import SignedSearchPages,SearchCursorError

class Service(SQLiteModelSearch):
    def __init__(self):
        self.calls=[]
        self.authorize=lambda principal:principal!="denied"
    def filled_page(self,principal,query,*,limit,offset,**options):
        self.calls.append((principal,query,offset))
        rows=list(range(offset,min(5,offset+limit)))
        return {"items":rows,"returned":len(rows),"next_offset":offset+limit if offset+limit<5 else None}

def setup(**options):
    service=Service()
    return SignedSearchPages(service,b"k"*32,**{"namespace":"articles","scope":lambda p:p,**options}),service

def test_traversal():
    pager,_=setup()
    first=pager.page("a","query",limit=2)
    assert first["items"]==[0,1] and "next_offset" not in first
    second=pager.page("a","query",limit=2,cursor=first["next_cursor"])
    assert second["items"]==[2,3]

def test_query_binding():
    p,s=setup();token=p.page("a","query",limit=2)["next_cursor"]
    with pytest.raises(SearchCursorError):p.page("a","another",limit=2,cursor=token)
    assert len(s.calls)==1

def test_scope_binding():
    p,s=setup();token=p.page("a","query",limit=2)["next_cursor"]
    with pytest.raises(SearchCursorError):p.page("b","query",limit=2,cursor=token)

def test_size_binding():
    p,s=setup();token=p.page("a","query",limit=2)["next_cursor"]
    with pytest.raises(SearchCursorError):p.page("a","query",limit=1,cursor=token)

def test_revision_binding():
    generation=["1"];p,s=setup(revision=lambda:generation[0])
    token=p.page("a","query",limit=2)["next_cursor"];generation[0]="2"
    with pytest.raises(SearchCursorError):p.page("a","query",limit=2,cursor=token)

def test_namespace_binding():
    p,s=setup();token=p.page("a","query",limit=2)["next_cursor"]
    other,_=setup(namespace="other")
    with pytest.raises(SearchCursorError):other.page("a","query",limit=2,cursor=token)

def test_tamper_and_expiry(monkeypatch):
    p,s=setup(ttl=1);token=p.page("a","query",limit=2)["next_cursor"]
    bad=token[:-1]+("1" if token[-1]=="0" else "0")
    with pytest.raises(SearchCursorError):p.page("a","query",limit=2,cursor=bad)
    import time
    now=time.time()
    monkeypatch.setattr(time,"time",lambda:now+2)
    with pytest.raises(SearchCursorError):p.page("a","query",limit=2,cursor=token)

def test_denied_before_search():
    p,s=setup()
    with pytest.raises(PermissionError):p.page("denied","query")
    assert s.calls==[]

def test_collect_budget():
    p,s=setup()
    assert p.collect("a","query",limit=2)==[0,1,2,3,4]
    with pytest.raises(ValueError):p.collect("a","query",limit=2,maximum=3)
    with pytest.raises(ValueError):list(p.pages("a","query",limit=2,maximum_pages=1))

def test_http_private():
    p,s=setup();app=FastAPI();app.include_router(p.router(lambda:"a"))
    with TestClient(app) as c:
        r=c.get("/search/cursor",params={"q":"query","limit":2})
        assert r.status_code==200 and r.headers["cache-control"]=="private, no-store"
        assert c.get("/search/cursor",params={"q":"query","cursor":"bad"}).status_code==422
