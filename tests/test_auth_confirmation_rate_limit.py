import pytest
from fastapi import FastAPI, Depends, Header
from fastapi.testclient import TestClient

from pyweb.auth import Auth, User
from pyweb.auth_password_confirmation_dependency import confirm_password
from pyweb.database import Database
from pyweb.services import RateLimiter


@pytest.fixture
def setup(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'confirmation.db'))
    User.__table__.create(db.engine)
    auth = Auth(db)
    with db.transaction() as s:
        ids = [User.create(s, email=f'u{i}@example.org',
                          password_hash=auth.hasher.hash('correct password')).id
               for i in range(2)]
    app = FastAPI()
    def current(x_account: int = Header()):
        return {'id': x_account}
    app.dependency_overrides[auth.current_user] = current
    limiter = RateLimiter(2, 60)
    @app.post('/one')
    def one(user=Depends(confirm_password(auth, limiter=limiter))):
        return user
    @app.post('/two')
    def two(user=Depends(confirm_password(auth, limiter=limiter))):
        return user
    class Unavailable:
        def allow(self, key):
            raise RuntimeError('internal details')
    @app.post('/unavailable')
    def unavailable(user=Depends(confirm_password(auth, limiter=Unavailable()))):
        return user
    yield app, ids
    db.engine.dispose()


def test_account_limit_shared_across_routes(setup):
    app, ids = setup
    with TestClient(app) as c:
        first = {'X-Account': str(ids[0])}
        second = {'X-Account': str(ids[1])}
        assert c.post('/one', headers=first, json={'password':'bad'}).status_code == 403
        assert c.post('/two', headers=first, json={'password':'bad'}).status_code == 403
        response = c.post('/one', headers=first, json={'password':'correct password'})
        assert response.status_code == 429
        assert response.headers['cache-control'] == 'no-store'
        assert c.post('/one', headers=second, json={'password':'correct password'}).status_code == 200


def test_limiter_outage_fails_closed(setup):
    app, ids = setup
    with TestClient(app) as c:
        response = c.post('/unavailable', headers={'X-Account':str(ids[0])},
                          json={'password':'correct password'})
        assert response.status_code == 503
        assert 'internal details' not in response.text
