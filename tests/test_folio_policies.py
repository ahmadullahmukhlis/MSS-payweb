import pytest
from fastapi import FastAPI, HTTPException, Header
from fastapi.testclient import TestClient
from pyweb.folio_policies import policy_page_router

def test_page_specific_dependency(tmp_path):
    (tmp_path/'index.html').write_text('Public')
    (tmp_path/'admin.html').write_text('Private')
    def admin(x_admin: str = Header(default='')):
        if x_admin!='yes':raise HTTPException(403,'Forbidden')
    app=FastAPI()
    app.include_router(policy_page_router(tmp_path,authorize=lambda *_:True, policies={'pages.admin':[admin]}))
    with TestClient(app) as c:
        assert c.get('/').text=='Public'
        assert c.get('/admin').status_code==403
        assert c.get('/admin',headers={'X-Admin':'yes'}).text=='Private'
    with pytest.raises(ValueError):
        policy_page_router(tmp_path,authorize=lambda *_:True,policies={'pages.missing':[admin]})
