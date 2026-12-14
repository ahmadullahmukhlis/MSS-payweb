import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from pyweb.inertia import Inertia


@pytest.mark.parametrize('header', [
    'X-Inertia', 'X-Inertia-Version', 'X-Inertia-Partial-Component',
    'X-Inertia-Partial-Data', 'X-Inertia-Partial-Except', 'X-Inertia-Reset',
    'X-Inertia-Except-Once-Props', 'X-Inertia-Infinite-Scroll-Merge-Intent',
])
def test_duplicate_control_headers_are_rejected_before_loading(header):
    app = FastAPI()
    calls = []
    adapter = Inertia(shared=lambda request: calls.append(1) or {})
    @app.get('/')
    def page(request: Request):
        return adapter.render(request, 'Home', {'private': lambda: calls.append(2)})
    with TestClient(app) as client:
        response = client.get('/', headers=[(header, 'true'), (header, 'false')])
        assert response.status_code == 400
        assert response.headers['cache-control'] == 'no-store'
        assert calls == []
        assert client.get('/', headers={'X-Inertia': 'true'}).status_code == 200
        assert calls == [1, 2]


def test_single_partial_header_remains_compatible():
    app = FastAPI()
    adapter = Inertia()
    @app.get('/')
    def page(request: Request):
        return adapter.render(request, 'Home', {'a': 1, 'b': 2})
    with TestClient(app) as client:
        response = client.get('/', headers={'X-Inertia': 'true',
            'X-Inertia-Partial-Component': 'Home', 'X-Inertia-Partial-Data': 'a,b'})
        assert response.status_code == 200
        assert response.json()['props'] == {'a': 1, 'b': 2}
