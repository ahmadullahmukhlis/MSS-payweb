from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
from pyweb.precognition import LiveForm


def setup():
    form = LiveForm({'email':'required|email','password':'required|string|min:8','confirm':'required|string|same:password'})
    app = FastAPI()
    saved = []
    def user(request: Request):
        if request.headers.get('Authorization') != 'Bearer test':
            raise HTTPException(401, 'Unauthorized')
        return 7
    app.include_router(form.router(user, lambda user, request: request.headers.get('X-Allowed') == 'yes', max_bytes=256))
    @app.post('/submit')
    def submit(data: dict):
        validated = form.validate_http(data)
        saved.append(validated)
        return {'ok': True}
    return TestClient(app), saved


def headers(fields='email'):
    return {'Authorization':'Bearer test','X-Allowed':'yes','Precognition':'true','Precognition-Validate-Only':fields}


def test_selected_preview_and_full_submission():
    client, saved = setup()
    r = client.post('/validate', json={'email':'a@example.org'}, headers=headers())
    assert r.status_code == 204 and r.headers['Precognition-Success'] == 'true'
    assert r.headers['Cache-Control'] == 'no-store' and not r.content and saved == []
    r = client.post('/submit', json={'email':'a@example.org'})
    assert r.status_code == 422 and saved == []
    r = client.post('/submit', json={'email':'a@example.org','password':'long-secret','confirm':'long-secret'})
    assert r.status_code == 200 and len(saved) == 1


def test_selected_errors_and_cross_field_rules():
    client, saved = setup()
    r = client.post('/validate', json={'email':'private-invalid'}, headers=headers())
    assert r.status_code == 422 and set(r.json()['errors']) == {'email'}
    assert 'private-invalid' not in r.text and saved == []
    r = client.post('/validate', json={'password':'one','confirm':'two'}, headers=headers('confirm'))
    assert r.status_code == 422 and set(r.json()['errors']) == {'confirm'}
    assert client.post('/validate', json={'password':'one','confirm':'one'}, headers=headers('confirm')).status_code == 204


def test_auth_and_policy():
    client, saved = setup()
    assert client.post('/validate', json={}, headers={}).status_code == 401
    assert client.post('/validate', json={}, headers={**headers(),'X-Allowed':'no'}).status_code == 403
    assert client.post('/validate', json={}, headers={**headers(),'Precognition':'false'}).status_code == 400
    assert saved == []


def test_invalid_selection_and_body_limits():
    client, saved = setup()
    for fields in ('unknown','email,email',''):
        assert client.post('/validate', json={}, headers=headers(fields)).status_code == 400
    assert client.post('/validate', json={'extra':1}, headers=headers()).status_code == 422
    h = {**headers(),'Content-Type':'application/json'}
    for body in ('{"email":"a","email":"b"}', '{"email":NaN}', '{'):
        assert client.post('/validate', content=body, headers=h).status_code == 400
    assert client.post('/validate', json={'email':'x'*300}, headers=headers()).status_code == 413
    assert client.post('/validate', content='email=a', headers=headers()).status_code == 415
    assert saved == []
