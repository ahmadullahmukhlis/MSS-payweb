from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.folio_binding import bound_pages,positive_id
def test_bound_page_checks_policy_before_lookup(tmp_path):
    (tmp_path/"[id].html").write_text("{{ bound.id.title }}")
    calls=[]
    def resolve(request,raw):
        calls.append(raw);return {"title":"Public"} if positive_id(raw)==1 else None
    app=FastAPI();app.include_router(bound_pages(tmp_path,authorize=lambda r,p,v:r.headers.get("X-Test")=="yes",bindings={"pages.[id]":{"id":resolve}}))
    with TestClient(app) as c:
        assert c.get("/1").status_code==404 and calls==[]
        assert c.get("/1",headers={"X-Test":"yes"}).text=="Public"
        assert c.get("/2",headers={"X-Test":"yes"}).status_code==404
        assert c.get("/01",headers={"X-Test":"yes"}).status_code==404
