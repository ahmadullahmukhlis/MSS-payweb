import pytest
from fastapi import Request, HTTPException
from fastapi.testclient import TestClient

from pyweb import Application, Database, Model
from pyweb.auth import Auth
from pyweb.session_flash import SessionFlash


@pytest.fixture
def app(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'batch.sqlite'))
    auth = Auth(db, secure_cookies=False)
    Model.metadata.create_all(db.engine)
    flash = SessionFlash(auth.sessions)
    app = Application()
    app.include_router(auth.router)

    @app.post('/flash-batch')
    def store(request: Request, data: dict):
        try:
            flash.put_many(request, data)
        except ValueError:
            raise HTTPException(422, 'Invalid batch') from None
        return {'ok': True}

    @app.get('/flash-batch')
    def pull(request: Request):
        return flash.pull_many(request, ['notice', 'errors', 'missing'])

    yield app
    db.engine.dispose()


def login(client, name):
    credentials = {'email': name + '@example.org', 'password': 'example-password-123'}
    assert client.post('/auth/register', json=credentials).status_code == 201
    response = client.post('/auth/session/login', json=credentials)
    assert response.status_code == 200
    return {'X-CSRF-Token': response.json()['csrf_token']}


def test_batch_is_atomic_one_use_and_session_bound(app):
    with TestClient(app) as a, TestClient(app) as b:
        headers = login(a, 'first')
        login(b, 'second')
        assert a.post('/flash-batch', json={'notice': 'old'}).status_code == 403
        assert a.post('/flash-batch', json={'notice': 'old'}, headers=headers).status_code == 200
        assert a.post('/flash-batch', json={'notice': 'new', 'errors': None},
                      headers=headers).status_code == 200
        assert b.get('/flash-batch').json() == {}
        assert a.get('/flash-batch').json() == {'notice': 'new', 'errors': None}
        assert a.get('/flash-batch').json() == {}


def test_invalid_batch_does_not_partially_write(app):
    with TestClient(app) as client:
        headers = login(client, 'first')
        assert client.post('/flash-batch', json={'notice': 'old'}, headers=headers).status_code == 200
        for invalid in ({'notice': 'new', 'errors': 'x' * 8193},
                        {'notice': 'new', '../bad': 1}):
            assert client.post('/flash-batch', json=invalid, headers=headers).status_code == 422
        assert client.get('/flash-batch').json() == {'notice': 'old'}
