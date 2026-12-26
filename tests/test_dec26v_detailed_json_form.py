import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.form_composite import CompositeForm
from pyweb.form_indexed_repeater import IndexedFormRepeater
from pyweb.form_typed_fields import Field
from pyweb.form_json_detailed import DetailedJsonCompositeForm
from pyweb.validation import ValidationError

def build(**options):
    return DetailedJsonCompositeForm(CompositeForm({"customer.name":Field(),"tags":Field(int,multiple=True,required=False,default=[])},
        repeaters=[IndexedFormRepeater("items",{"sku":Field(),"qty":Field(int)},unique_by="sku",minimum_rows=1)]),**options)

def payload():return {"customer":{"name":"A"},"items":[{"sku":"X","qty":2}]}

def test_success():assert build().decode(payload())["items"][0]["qty"]==2

def test_required_paths():
    data={"items":[{"sku":"X"}]}
    assert set(build().result(data)["errors"])=={"customer.name","items.0.qty"}

def test_indexed_scalar_errors():
    data=payload();data["items"][0]["qty"]="bad"
    assert build().result(data)["errors"]=={"items.0.qty":["Invalid form value."]}

def test_multiple_values():
    data=payload();data["tags"]=[1,"bad"]
    assert "tags.1" in build().result(data)["errors"]

def test_duplicates():
    data=payload();data["items"]*=2
    assert "items.1.sku" in build().result(data)["errors"]

def test_unknown_key_not_reflected():
    data=payload();data["items"][0]["private_client_key"]=1
    assert build().result(data)["errors"]=={"items.0":["Unexpected form fields."]}

def test_row_shape():
    data=payload();data["items"]=[None]
    assert "items.0" in build().result(data)["errors"]

def test_error_budget():
    assert len(build(max_errors=1).result({"items":[{}]})["errors"])==1

def test_defaults_isolated():
    s=build();s.decode(payload())["tags"].append(1)
    assert s.decode(payload())["tags"]==[]

def test_http():
    app=FastAPI();schema=build()
    @app.post("/form")
    def form(data=Depends(schema.dependency(lambda:"a",lambda *a:True))):return data
    @app.post("/denied")
    def denied(data=Depends(schema.dependency(lambda:"a",lambda *a:False))):return data
    c=TestClient(app)
    r=c.post("/form",json={"items":[{"sku":"X"}]})
    assert r.status_code==422 and "items.0.qty" in r.json()["detail"]["errors"]
    assert r.headers["cache-control"]=="private, no-store"
    assert c.post("/denied",json={}).status_code==403
