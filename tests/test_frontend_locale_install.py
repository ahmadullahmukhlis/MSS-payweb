import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_locale_install import FrontendLocaleSettings,install_frontend_locales_from_env

def test_opt_in_public_locale_catalogs(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello","bye":"Bye"}')
    (tmp_path/"ps.json").write_text('{"hello":"سلام"}',encoding="utf-8")
    (tmp_path/"internal.json").write_text('{"private":"not public"}')
    app=FastAPI();c=TestClient(app)
    assert not install_frontend_locales_from_env(app,environ={})
    assert c.get("/api/frontend/locales/en").status_code==404
    env={"PYWEB_FRONTEND_LOCALES":"en,ps","PYWEB_FRONTEND_LOCALE_DIRECTORY":str(tmp_path)}
    assert install_frontend_locales_from_env(app,environ=env)
    assert not install_frontend_locales_from_env(app,environ=env)
    assert c.get("/api/frontend/locales/ps").json()=={"hello":"سلام","bye":"Bye"}
    assert c.get("/api/frontend/locales/internal").status_code==404
    (tmp_path/"ps.json").write_text('{"hello":"changed"}')
    assert c.get("/api/frontend/locales/ps").json()["hello"]=="سلام"
    with pytest.raises(ValueError):install_frontend_locales_from_env(app,environ={**env,"PYWEB_FRONTEND_LOCALES":"en"})

def test_invalid_public_catalogs(tmp_path):
    path=tmp_path/"en.json"
    settings=FrontendLocaleSettings(("en",),directory=str(tmp_path))
    for payload in ('{"x":"a","x":"b"}','{"x":1}','{"__proto__":"x"}'):
        path.write_text(payload)
        with pytest.raises(ValueError):settings.load()
    for value in ("../en","en,en","ps"):
        with pytest.raises(ValueError):FrontendLocaleSettings.from_env({"PYWEB_FRONTEND_LOCALES":value})
    path.unlink();target=tmp_path/"other";target.write_text('{}');path.symlink_to(target)
    with pytest.raises(OSError):settings.load()
