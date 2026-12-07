import pytest
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from pyweb.http_problem_details import problem,install_problem_handler

def test_handler():
    app=FastAPI()
    install_problem_handler(app)
    @app.get("/x")
    def route(): raise HTTPException(401,"private detail",headers={"WWW-Authenticate":"Bearer"})
    r=TestClient(app).get("/x")
    assert r.status_code==401
    assert r.headers["content-type"]=="application/problem+json"
    assert r.headers["www-authenticate"]=="Bearer"
    assert "private detail" not in r.text

def test_reserved():
    with pytest.raises(ValueError): problem(400,"bad",extensions={"status":200})
