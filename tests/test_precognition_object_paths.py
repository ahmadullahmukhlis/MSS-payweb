import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.nested_validation import Field,Object,Each
from pyweb.precognition_nested import ObjectPathLiveForm,NestedLiveForm
from pyweb.validation import ValidationError

def schema():
    return Object({"profile":Object({"name":Field("string"),"age":Field("integer")}),
                   "items":Each(Object({"qty":Field("integer")}))})

def test_precise_selection_and_final_validation():
    form=ObjectPathLiveForm(schema())
    form.preview({"profile":{"name":"A","age":"invalid"}},["profile.name"])
    with pytest.raises(ValidationError):form.validate({"profile":{"name":"A","age":"invalid"},"items":[]})
    with pytest.raises(ValidationError) as exc:form.preview({"profile":{}},["profile.name"])
    assert "profile.name" in exc.value.errors
    with pytest.raises(ValidationError):form.preview({"profile":{"name":"A","unknown":1}},["profile.name"])
    form.preview({"items":[{"qty":2}]},["items"])

def test_overlap_and_array_paths_not_supported():
    form=ObjectPathLiveForm(schema())
    for fields in (["profile","profile.name"],["items.0.qty"],["profile.name","profile.name"]):
        with pytest.raises(ValueError):form.preview({},fields)

def test_http_and_legacy_selection():
    app=FastAPI()
    form=ObjectPathLiveForm(schema())
    app.include_router(form.router(lambda:"u",lambda *a:True))
    c=TestClient(app)
    headers={"Precognition":"true","Precognition-Validate-Only":"profile.name"}
    assert c.post("/validate",json={"profile":{"name":"A"}},headers=headers).status_code==204
    assert c.post("/validate",json={"profile":{}},headers=headers).status_code==422
    assert not NestedLiveForm(schema()).valid_selection(["profile.name"])
