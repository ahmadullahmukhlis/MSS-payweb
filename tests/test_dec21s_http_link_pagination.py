import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from starlette.datastructures import QueryParams
from pyweb import http_link_pagination as p
URL="https://example.com/items?filter=x"
def test_count(): assert p.pagination_page_count(21,10)==3
def test_bounds(): assert p.pagination_bounds(21,10,3)==(20,21)
def test_query(): assert p.pagination_query(QueryParams("page=2&per_page=5"))=={"page":2,"per_page":5}
def test_dependency():
    app=FastAPI()
    @app.get("/")
    def route(q=Depends(p.pagination_dependency())): return q
    assert TestClient(app).get("/?page=2").json()=={"page":2,"per_page":20}
def test_item(): assert p.pagination_page_for_item(21,10,21)==3
def test_links(): assert p.pagination_links_document(URL,21,10,1)["prev"] is None
def test_rows():
    assert p.pagination_validate_rows([21],21,10,3)==[21]
    with pytest.raises(ValueError): p.pagination_validate_rows([],21,10,3)
def test_document(): assert p.pagination_document([1],URL,1,10)["meta"]["total"]==1
def test_json_response(): assert p.pagination_json_response([1],URL,1,10).headers["x-total-count"]=="1"
def test_collection(): assert p.pagination_collection_response([1,2],URL,2,1).status_code==200
