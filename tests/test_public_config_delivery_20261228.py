import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import frontend_public_config_contract as m

def test_incremental_exact_budget():
    values={"PUBLIC_A":"سلام","PUBLIC_B":False}
    data=m.public_config(values,allowed=values)
    assert m.public_config(values,allowed=values,max_bytes=len(data))==data
    with pytest.raises(ValueError):m.public_config(values,allowed=values,max_bytes=len(data)-1)
    with pytest.raises(ValueError):m.public_config({},allowed=[],max_bytes=1)

def test_unsafe_values_and_names():
    for value in (float("nan"),float("inf"),2**5000,"\ud800"):
        with pytest.raises(ValueError):m.public_config({"PUBLIC_A":value},allowed=["PUBLIC_A"])
    with pytest.raises(ValueError):m.public_names(["PUBLIC_"+"a"*128])

def test_rule_defaults_preflight():
    with pytest.raises(ValueError):m.public_config_rules({"PUBLIC_A":{"type":float,"default":float("inf")}})

def test_environment_scalar_bounds():
    rules={"PUBLIC_A":{"type":int}}
    for value in ("["*17000,"true","{}", "NaN"):
        with pytest.raises(ValueError):m.public_config_environment_values({"PUBLIC_A":value},rules)

def test_get_head_snapshot_and_secret_exclusion():
    values={"PUBLIC_A":"old","SECRET":"private"}
    app=FastAPI();app.include_router(m.public_config_rule_router(values,{"PUBLIC_A":{"type":str}}))
    values["PUBLIC_A"]="new"
    c=TestClient(app);g=c.get("/frontend/config");h=c.head("/frontend/config")
    assert g.json()=={"PUBLIC_A":"old"} and h.content==b""
    assert h.headers["etag"]==g.headers["etag"] and int(h.headers["content-length"])==len(g.content)
    assert h.headers["cache-control"]=="no-store"
