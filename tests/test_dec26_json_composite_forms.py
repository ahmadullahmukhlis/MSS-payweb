from decimal import Decimal

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from pyweb.form_composite import CompositeForm
from pyweb.form_indexed_repeater import IndexedFormRepeater
from pyweb.form_json_composite import JsonCompositeForm
from pyweb.form_typed_fields import Field
from pyweb.form_value_parsers import checkbox, decimal_number


def build(**options):
    return JsonCompositeForm(CompositeForm(
        {"customer.name": Field(), "active": Field(checkbox),
         "tags": Field(required=False, multiple=True, default=["default"])},
        repeaters=[IndexedFormRepeater("items", {
            "sku": Field(), "price": Field(decimal_number()), "qty": Field(int),
        }, unique_by="sku")], **options))


def payload():
    return {"customer": {"name": "A"}, "active": False,
            "items": [{"sku": "X", "price": "1.20", "qty": 2}]}


def test_mixed_typed_json():
    data = build().decode(payload())
    assert data["active"] is False
    assert data["items"] == [{"sku": "X", "price": Decimal("1.20"), "qty": 2}]


def test_optional_list_explicit_empty():
    value = payload()
    value["tags"] = []
    assert build().decode(value)["tags"] == []


def test_isolated_defaults():
    p = build()
    p.decode(payload())["tags"].append("new")
    assert p.decode(payload())["tags"] == ["default"]


@pytest.mark.parametrize("key,value", [("active", None), ("active", {}),
                                        ("customer", {"name": "A", "secret": 1})])
def test_reject_bad_shapes(key, value):
    data = payload()
    data[key] = value
    with pytest.raises(ValueError):
        build().decode(data)


def test_unknown_root():
    data = payload()
    data["unexpected"] = True
    with pytest.raises(ValueError):
        build().decode(data)


def test_duplicate_row():
    data = payload()
    data["items"] *= 2
    with pytest.raises(ValueError):
        build().decode(data)


def test_total_rows():
    data = payload()
    data["items"].append({"sku": "Y", "price": "1", "qty": 2})
    with pytest.raises(ValueError):
        build(maximum_rows=1).decode(data)


def test_pair_budget():
    with pytest.raises(ValueError):
        build(maximum_pairs=1).decode(payload())


def test_cross_field_rule():
    with pytest.raises(ValueError):
        build(rules=[lambda data: data["active"]]).decode(payload())


def test_http():
    app = FastAPI()
    schema = build()
    @app.post("/records")
    def create(data=Depends(schema.dependency(lambda: "actor", lambda a, r: True))):
        return data
    @app.post("/denied")
    def denied(data=Depends(schema.dependency(lambda: "actor", lambda a, r: False))):
        return data
    client = TestClient(app)
    assert client.post("/records", json=payload()).json()["active"] is False
    assert client.post("/denied", json=payload()).status_code == 403
    assert client.post("/records", json={"active": True}).status_code == 422
