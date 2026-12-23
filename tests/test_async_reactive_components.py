import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb.reactive import AsyncComponents


class Input(BaseModel):
    value: str


async def yes(*args):
    return True


async def no(*args):
    return False


def setup(*, permission=yes, action_permission=yes, user=1, **options):
    state = {"value": "initial"}
    async def load(_):
        return state
    async def save(_, data):
        state["value"] = data.value
    components = AsyncComponents(permission, authorize_action=action_permission, **options)
    components.register("editor", "{{ value }}", load, {"save": (Input, save)})
    app = FastAPI()
    app.include_router(components.router(lambda: user))
    return TestClient(app), state, components


def test_async_loader_and_action():
    c, state, _ = setup()
    assert c.get("/components/editor").json() == {"html": "initial"}
    response = c.post("/components/editor", json={"action": "save", "data": {"value": "<b>"}})
    assert response.json() == {"html": "&lt;b&gt;"}
    assert state["value"] == "<b>"
    assert response.headers["cache-control"] == "no-store"


def test_async_component_denied():
    c, _, _ = setup(permission=no)
    assert c.get("/components/editor").status_code == 403


def test_async_action_denied():
    c, state, _ = setup(action_permission=no)
    assert c.post("/components/editor", json={"action": "save", "data": {"value": "changed"}}).status_code == 403
    assert state["value"] == "initial"


def test_truthy_and_anonymous_denied():
    for options in ({"permission": lambda *_: 1}, {"user": None}):
        c, _, _ = setup(**options)
        assert c.get("/components/editor").status_code == 403


def test_sync_and_callable_policies():
    class Policy:
        async def __call__(self, *args):
            return True
    c, _, _ = setup(permission=Policy(), action_permission=lambda *_: True)
    assert c.get("/components/editor").status_code == 200


def test_action_and_data_errors():
    c, state, _ = setup(max_data_bytes=40)
    assert c.post("/components/editor", json={"action": "unknown", "data": {}}).status_code == 400
    assert c.post("/components/editor", json={"action": "save", "data": {}}).status_code == 422
    assert c.post("/components/editor", json={"action": "save", "data": {"value": "x"*100}}).status_code == 413
    assert state["value"] == "initial"


def test_component_and_action_budgets():
    _, _, components = setup(max_components=1)
    with pytest.raises(ValueError):
        components.register("extra", "x", lambda _: {}, {})
    components = AsyncComponents(yes, authorize_action=yes, max_actions=1)
    with pytest.raises(ValueError):
        components.register("extra", "x", lambda _: {}, {"a": (Input, yes), "b": (Input, yes)})


def test_template_budget():
    components = AsyncComponents(yes, authorize_action=yes, max_html_bytes=5)
    with pytest.raises(ValueError):
        components.register("extra", "x"*6, lambda _: {}, {})


def test_output_budget():
    components = AsyncComponents(yes, authorize_action=yes, max_html_bytes=20)
    components.register("extra", "{{ text }}", lambda _: {"text": "x"*21}, {})
    app = FastAPI()
    app.include_router(components.router(lambda: 1))
    assert TestClient(app).get("/components/extra").status_code == 500


def test_explicit_action_authorization_required():
    with pytest.raises(TypeError):
        AsyncComponents(yes, authorize_action=None)
