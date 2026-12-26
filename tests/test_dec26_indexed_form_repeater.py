from urllib.parse import urlencode

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from pyweb.form_indexed_repeater import IndexedFormRepeater
from pyweb.form_typed_fields import Field
from pyweb.form_urlencoded import FormData


def form(*pairs):
    return FormData(urlencode(pairs).encode("ascii"))


def schema(**options):
    return IndexedFormRepeater("items", {
        "sku": Field(str),
        "quantity": Field(int),
        "details.note": Field(str, required=False, default=""),
        "tags": Field(str, required=False, multiple=True, default=[]),
    }, **options)


def test_typed_rows_in_index_order():
    result = schema().decode(form(
        ("items[1][sku]", "B"), ("items[1][quantity]", "4"),
        ("items[0][sku]", "A"), ("items[0][quantity]", "2"),
    ))
    assert result["items"][0]["quantity"] == 2
    assert result["items"][1]["sku"] == "B"


def test_nested_and_repeated_fields():
    result = schema().decode(form(
        ("items[0][sku]", "A"), ("items[0][quantity]", "1"),
        ("items[0][details][note]", "note"),
        ("items[0][tags][]", "x"), ("items[0][tags][]", "y"),
    ))
    assert result["items"][0]["details"] == {"note": "note"}
    assert result["items"][0]["tags"] == ["x", "y"]


def test_defaults_isolated():
    result = schema().decode(form(
        ("items[0][sku]", "A"), ("items[0][quantity]", "1"),
        ("items[1][sku]", "B"), ("items[1][quantity]", "2"),
    ))["items"]
    result[0]["tags"].append("new")
    assert result[1]["tags"] == []


def test_empty_and_required_rows():
    assert schema().decode(form()) == {"items": []}
    with pytest.raises(ValueError):
        schema(minimum_rows=1).decode(form())


@pytest.mark.parametrize("wire", ["items[01][sku]", "items[-1][sku]",
    "items[0][unknown]", "items[0][__proto__]", "other[0][sku]"])
def test_unknown_or_noncanonical_wire_names(wire):
    with pytest.raises(ValueError):
        schema().decode(form((wire, "x")))


def test_sparse_index():
    with pytest.raises(ValueError):
        schema().decode(form(("items[1][sku]", "A"), ("items[1][quantity]", "1")))


def test_row_budget():
    with pytest.raises(ValueError):
        schema(maximum_rows=1).decode(form(("items[1][sku]", "A")))
    with pytest.raises(ValueError):
        schema(max_pairs_per_row=1).decode(form(
            ("items[0][sku]", "A"), ("items[0][quantity]", "1")))


def test_scalar_duplicates_and_required_field():
    with pytest.raises(ValueError):
        schema().decode(form(("items[0][sku]", "A")))
    with pytest.raises(ValueError):
        schema().decode(form(("items[0][sku]", "A"), ("items[0][sku]", "B"),
            ("items[0][quantity]", "1")))


def test_unique_rows():
    with pytest.raises(ValueError):
        schema(unique_by="sku").decode(form(
            ("items[0][sku]", "A"), ("items[0][quantity]", "1"),
            ("items[1][sku]", "A"), ("items[1][quantity]", "2")))


def test_http_dependency():
    app = FastAPI()
    repeater = schema()
    def user():
        return "actor"
    @app.post("/items")
    def items(data=Depends(repeater.dependency(user, lambda actor, request: True))):
        return data
    @app.post("/denied")
    def denied(data=Depends(repeater.dependency(user, lambda actor, request: False))):
        return data
    client = TestClient(app)
    data = {"items[0][sku]": "A", "items[0][quantity]": "3"}
    assert client.post("/items", data=data).json()["items"][0]["quantity"] == 3
    assert client.post("/denied", data=data).status_code == 403
    assert client.post("/items", data={"items[0][sku]": "A"}).status_code == 422
