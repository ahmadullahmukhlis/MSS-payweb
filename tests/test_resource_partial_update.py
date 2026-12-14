import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pyweb.core import Router
from pyweb.core_router_nested_resources import nested_resource


class Controller:
    def show(self, id: int):
        return {'id': id}

    def update(self, id: int):
        return {'mode': 'replace', 'id': id}

    def partial_update(self, id: int):
        return {'mode': 'partial', 'id': id}


def test_resource_distinct_patch_and_put_handlers():
    router = Router()
    router.resource('/products', Controller(), only=['show', 'update', 'partial_update'])
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        assert client.put('/products/2').json() == {'mode': 'replace', 'id': 2}
        assert client.patch('/products/2').json() == {'mode': 'partial', 'id': 2}
    assert str(app.url_path_for('products.partial_update', id=2)) == '/products/2'


def test_nested_patch_preserves_parent_parameter():
    class Child:
        def partial_update(self, account_id: int, id: int):
            return {'account_id': account_id, 'id': id}
    router = Router()
    nested_resource(router, '/accounts/items', Child(), parent_parameter='account_id',
                    name='accounts.items', only=['partial_update'])
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        assert client.patch('/accounts/3/items/7').json() == {'account_id': 3, 'id': 7}
        assert client.put('/accounts/3/items/7').status_code == 405


def test_default_resource_backward_compatibility():
    class Legacy:
        def index(self): return []
        def store(self): return {}
        def show(self, id: int): return {}
        def update(self, id: int): return {}
        def destroy(self, id: int): return {}
    router = Router()
    router.resource('/legacy', Legacy())
    assert len(router.routes) == 5
    with pytest.raises(ValueError):
        Router().resource('/bad', Legacy(), only=['partial_update'])
    class Modern(Legacy):
        def partial_update(self, id: int): return {}
    modern = Router()
    modern.resource('/modern', Modern())
    assert len(modern.routes) == 6
