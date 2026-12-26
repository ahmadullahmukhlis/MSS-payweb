import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.nested_validation import Object, Each, Field
from pyweb.precognition_indexed import IndexedPathLiveForm
from pyweb.validation import ValidationError


def form(**options):
    return IndexedPathLiveForm(Object({
        "items": Each(Object({"sku": Field("string"), "qty": Field("integer|min:1")}), max_items=4),
        "extra": Object({"name": Field("string")}, required=False),
    }), **options)


def test_selected_sibling():
    form().preview({"items": [{"sku": "X", "qty": 0}]}, ["items.0.sku"])


def test_indexed_error():
    with pytest.raises(ValidationError) as e:
        form().preview({"items": [{"qty": 0}]}, ["items.0.qty"])
    assert "items.0.qty" in e.value.errors


def test_missing_index():
    with pytest.raises(ValidationError) as e:
        form().preview({"items": []}, ["items.0.sku"])
    assert "items.0.sku" in e.value.errors


def test_canonical_index():
    f = form()
    assert not f.valid_selection(["items.01.sku"])
    assert not f.valid_selection(["items.4.sku"])


def test_overlap():
    assert not form().valid_selection(["items", "items.0.sku"])


def test_unknown_ancestor_fields():
    with pytest.raises(ValidationError) as e:
        form().preview({"items": [{"sku": "X", "secret": 1}]}, ["items.0.sku"])
    assert "items.0" in e.value.errors


def test_array_cardinality():
    with pytest.raises(ValidationError):
        form().preview({"items": [{"sku": "X"}]*5}, ["items.0.sku"])


def test_optional_parent():
    form().preview({"items": []}, ["extra.name"])


def test_full_submission_still_validates():
    with pytest.raises(ValidationError):
        form().validate({"items": [{"sku": "X", "qty": 0}]})


def test_http():
    app = FastAPI()
    app.include_router(form().router(lambda: "actor", lambda a, r: True))
    client = TestClient(app)
    headers = {"Precognition": "true", "Precognition-Validate-Only": "items.0.sku"}
    assert client.post("/validate", json={"items": [{"sku": "X"}]}, headers=headers).status_code == 204
    assert client.post("/validate", json={"items": [{}]}, headers=headers).status_code == 422
