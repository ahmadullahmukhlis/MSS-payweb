import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import api_resource_includes as i
A=("author","author.company","tags")
def test_header(): assert i.include_header(["author"],A)=="author"
def test_union(): assert i.include_union("author","tags",A)=="author,tags"
def test_difference(): assert i.include_difference("author,tags","tags",A)=="author"
def test_roots(): assert i.include_roots("author,author.company,tags",A)==("author","tags")
def test_ancestors(): assert i.include_ancestors("author.company",A)=={"author.company":("author",)}
def test_require():
    with pytest.raises(ValueError): i.include_require("author",A,["tags"])
def test_headers():
    with pytest.raises(ValueError): i.include_from_headers(["author","tags"],A)
def test_plan(): assert i.include_plan("author.company",A)["tree"]=={"author":{"company":{}}}
def test_project(): assert i.include_project({"author":{"company":{"id":1},"secret":2}},"author.company",A)=={"author":{"company":{"id":1}}}
def test_dependency():
    app=FastAPI()
    @app.get("/")
    def route(paths=Depends(i.include_dependency(A))): return paths
    c=TestClient(app)
    assert c.get("/?include=author").json()==["author"]
    assert c.get("/?include=unknown").status_code==400
