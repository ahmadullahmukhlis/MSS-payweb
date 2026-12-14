import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pyweb import Database
from pyweb.deployment_health_probes import health_router


def test_public_health_probes_can_hide_internal_dependencies(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'health.db'))
    app = FastAPI()
    def failed():
        raise RuntimeError('private infrastructure details')
    app.include_router(health_router(db, {'internal_cache': failed}, expose_checks=False))
    try:
        with TestClient(app) as client:
            live = client.get('/health/live')
            assert live.json() == {'status': 'ok'}
            assert live.headers['cache-control'] == 'no-store'
            ready = client.get('/health/ready')
            assert ready.status_code == 503
            assert ready.json() == {'status': 'unavailable'}
            assert ready.headers['cache-control'] == 'no-store'
            assert 'private' not in ready.text and 'internal_cache' not in ready.text
    finally:
        db.engine.dispose()


def test_healthy_hidden_checks_and_invalid_configuration(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'healthy.db'))
    async def async_check():
        return True
    try:
        app = FastAPI()
        app.include_router(health_router(db, {'cache': lambda: True}, expose_checks=False))
        with TestClient(app) as client:
            response = client.get('/health/ready')
            assert response.status_code == 200
            assert response.json() == {'status': 'ok'}
        for checks in ({'database': lambda: True}, {'bad\nname': lambda: True},
                       {'async': async_check}):
            with pytest.raises(ValueError):
                health_router(db, checks)
        with pytest.raises(ValueError):
            health_router(db, expose_checks=1)
    finally:
        db.engine.dispose()


def test_coroutine_returning_sync_probe_is_unavailable_without_leak(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'async.db'))
    async def probe():
        return True
    app = FastAPI()
    app.include_router(health_router(db, {'cache': lambda: probe()}))
    try:
        with TestClient(app) as client:
            response = client.get('/health/ready')
            assert response.status_code == 503
            assert response.json()['checks']['cache'] == 'unavailable'
    finally:
        db.engine.dispose()
