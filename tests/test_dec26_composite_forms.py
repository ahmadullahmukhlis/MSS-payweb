from urllib.parse import urlencode

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from pyweb.form_composite import CompositeForm
from pyweb.form_indexed_repeater import IndexedFormRepeater
from pyweb.form_typed_fields import Field
from pyweb.form_urlencoded import FormData


def form(pairs):
    return FormData(urlencode(pairs))


def group(name="items", **options):
    return IndexedFormRepeater(name, {"sku": Field(str), "qty": Field(int)}, **options)


def test_mixed():
    c = CompositeForm({"customer.name": Field(str)}, repeaters=[group()])
    assert c.decode(form({"customer[name]": "A", "items[0][sku]": "X", "items[0][qty]": "2"})) == {
        "customer": {"name": "A"}, "items": [{"sku": "X", "qty": 2}]}


def test_multiple_repeaters():
    c = CompositeForm(repeaters=[group(), group("extras")])
    assert c.decode(form([])) == {"items": [], "extras": []}


def test_root_collision():
    with pytest.raises(ValueError):
        CompositeForm({"items.name": Field()}, repeaters=[group()])


def test_duplicate_groups():
    with pytest.raises(ValueError):
        CompositeForm(repeaters=[group(), group()])


def test_total_rows():
    c = CompositeForm(repeaters=[group(), group("extras")], maximum_rows=1)
    with pytest.raises(ValueError):
        c.decode(form({"items[0][sku]": "A", "extras[0][sku]": "B"}))


def test_pair_limit():
    c = CompositeForm(repeaters=[group()], maximum_pairs=1)
    with pytest.raises(ValueError):
        c.decode(form({"items[0][sku]": "A", "items[0][qty]": "1"}))


def test_unknown_fields():
    with pytest.raises(ValueError):
        CompositeForm(repeaters=[group()]).decode(form({"unknown": "x"}))


def test_required_group():
    with pytest.raises(ValueError):
        CompositeForm(repeaters=[group(minimum_rows=1)]).decode(form([]))


def test_cross_rules():
    c = CompositeForm({"limit": Field(int)}, repeaters=[group()],
                      rules=[lambda data: sum(r["qty"] for r in data["items"]) <= data["limit"]])
    with pytest.raises(ValueError):
        c.decode(form({"limit": "1", "items[0][sku]": "A", "items[0][qty]": "2"}))


def test_http():
    app = FastAPI()
    c = CompositeForm({"name": Field()}, repeaters=[group()])
    @app.post("/orders")
    def orders(data=Depends(c.dependency(lambda: "actor", lambda a, r: True))):
        return data
    @app.post("/denied")
    def denied(data=Depends(c.dependency(lambda: "actor", lambda a, r: False))):
        return data
    client = TestClient(app)
    assert client.post("/orders", data={"name": "A"}).json() == {"name": "A", "items": []}
    assert client.post("/denied", data={"name": "A"}).status_code == 403
