import pytest
from pyweb import breeze_recovery as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_recovery_prefix():
    assert m.recovery_prefix('/api/')=='/api'

def test_recovery_names():
    assert 'reset' in m.recovery_names()

def test_recovery_form():
    assert m.recovery_form('forgot')['fields']==('email',)

def test_recovery_selection():
    with pytest.raises(ValueError):m.recovery_selection(['unknown'])

def test_recovery_catalog():
    assert m.recovery_catalog(['verify'])['verify']['target']=='/api/account/email/verify'

def test_recovery_fields():
    assert m.recovery_fields('forgot',{'email':'a@example.test'})['email']=='a@example.test'

def test_recovery_missing_fields():
    assert m.recovery_missing_fields('reset',{})==('token','password','password_confirmation')

def test_recovery_route_paths():
    assert m.recovery_route_paths(['reset'])==('/breeze/reset',)

def test_selected_recovery_router():
    app=FastAPI();app.include_router(m.selected_recovery_router(['forgot']))
    client=TestClient(app);assert client.get('/breeze/forgot').status_code==200 and client.get('/breeze/reset').status_code==404

def test_recovery_route_report():
    assert m.recovery_route_report(m.selected_recovery_router(['verify']))=={'forms':('verify',),'script':True}
