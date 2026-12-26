import asyncio

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pyweb.remote_select_options import RemoteSelect


def service():
    rows = [
        {"id": "a", "label": "A", "disabled": False},
        {"id": "b", "label": "B", "disabled": True},
        {"id": "c", "label": "C", "disabled": False},
    ]
    return RemoteSelect(lambda *args: [], lambda actor, ids: [r for r in rows if r["id"] in ids],
                        lambda actor, row: row, lambda actor: actor == "ok")


def run(coro):
    return asyncio.run(coro)


def test_preserve_order():
    assert run(service().validate_selection("ok", ["c", "a"])) == ("c", "a")


@pytest.mark.parametrize("ids", [["missing"], ["a", "a"], ["b"], ["../a"]])
def test_invalid_selection(ids):
    with pytest.raises(ValueError):
        run(service().validate_selection("ok", ids))


def test_allow_disabled_policy():
    assert run(service().validate_selection("ok", ["b"], allow_disabled=True)) == ("b",)


def test_cardinality():
    with pytest.raises(ValueError):
        run(service().validate_selection("ok", [], minimum=1))
    with pytest.raises(ValueError):
        run(service().validate_selection("ok", ["a", "c"], maximum=1))


def test_changes():
    assert run(service().selection_changes("ok", ["gone", "a"], ["c", "a"])) == {
        "added": ("c",), "removed": ("gone",), "retained": ("a",), "selected": ("c", "a")}


def test_field_copy():
    source = {"roles": ["a"], "name": "record"}
    result = run(service().validate_selection_field("ok", source, "roles"))
    assert result == source
    assert result is not source and result["roles"] is not source["roles"]


def test_denied():
    with pytest.raises(PermissionError):
        run(service().validate_selection("no", []))


def test_dependency():
    app = FastAPI()
    p = service()
    @app.post("/roles")
    def roles(ids=Depends(p.selection_dependency(lambda: "ok", minimum=1))):
        return ids
    @app.post("/denied")
    def denied(ids=Depends(p.selection_dependency(lambda: "no"))):
        return ids
    client = TestClient(app)
    assert client.post("/roles", json={"ids": ["a"]}).json() == ["a"]
    assert client.post("/roles", json={"ids": ["b"]}).status_code == 422
    assert client.post("/roles", json={"ids": [], "extra": 1}).status_code == 422
    assert client.post("/denied", json={"ids": []}).status_code == 403
