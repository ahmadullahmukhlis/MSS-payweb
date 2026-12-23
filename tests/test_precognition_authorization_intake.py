import itertools

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.precognition import LiveForm

HEADERS = {'Precognition': 'true', 'Precognition-Validate-Only': 'email'}


def client_for(authorize):
    app = FastAPI()
    app.include_router(LiveForm({'email': 'required|email'}).router(
        lambda: 7, authorize, max_bytes=128))
    return TestClient(app)


def test_async_permission_denial_and_admission():
    async def deny(user, request):
        return False
    async def allow(user, request):
        return user == 7
    for callback, expected in [(deny, 403), (allow, 204)]:
        response = client_for(callback).post('/validate', json={'email': 'a@example.org'}, headers=HEADERS)
        assert response.status_code == expected
        assert response.headers['Cache-Control'] == 'no-store'


def test_async_callable_and_non_boolean_permission():
    class Policy:
        async def __call__(self, user, request):
            return False
    for callback in [Policy(), lambda *_: 1, lambda *_: 'allow', lambda *_: None]:
        assert client_for(callback).post('/validate', json={}, headers=HEADERS).status_code == 403


def test_sync_callback_returning_awaitable():
    async def denied():
        return False
    assert client_for(lambda *_: denied()).post('/validate', json={}, headers=HEADERS).status_code == 403


def test_authorization_precedes_malformed_input():
    response = client_for(lambda *_: False).post('/validate', content=b'not json')
    assert response.status_code == 403


def test_duplicate_content_type_rejected():
    headers = list(HEADERS.items()) + [('Content-Type', 'application/json'), ('Content-Type', 'application/json')]
    assert client_for(lambda *_: True).post('/validate', content=b'{}', headers=headers).status_code == 415


def test_unsupported_content_encoding_rejected():
    headers = {**HEADERS, 'Content-Encoding': 'gzip'}
    assert client_for(lambda *_: True).post('/validate', json={}, headers=headers).status_code == 415


def test_declared_body_length_rejected_early():
    headers = {**HEADERS, 'Content-Type': 'application/json', 'Content-Length': '999'}
    assert client_for(lambda *_: True).post('/validate', content=b'{}', headers=headers).status_code == 413


def test_invalid_field_rejected_before_large_body():
    headers = {**HEADERS, 'Precognition-Validate-Only': 'unknown'}
    assert client_for(lambda *_: True).post('/validate', json={'email': 'x' * 200}, headers=headers).status_code == 400


def test_overflow_float_rejected_as_invalid_json():
    headers = {**HEADERS, 'Content-Type': 'application/json'}
    assert client_for(lambda *_: True).post('/validate', content=b'{"email":1e999}', headers=headers).status_code == 400


def test_schema_mapping_and_rule_budget():
    with pytest.raises(TypeError):
        LiveForm([('email', 'email')])
    with pytest.raises(ValueError):
        LiveForm({'email': itertools.repeat('email')})
