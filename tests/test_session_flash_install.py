from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.session_flash_install import FlashSettings,install_flash_from_env

def test_configured_flash_install():
    auth=SimpleNamespace(spa_sessions=True,sessions=object())
    app=FastAPI()
    assert install_flash_from_env(app,auth,environ={}) is None
    assert TestClient(app).post("/api/account/flash/peek",json={"names":["notice"]}).status_code==404
    env={"PYWEB_PUBLIC_FLASH":"true","PYWEB_PUBLIC_FLASH_KEYS":"notice,errors","PYWEB_FLASH_MAX_ENTRIES":"8","PYWEB_FLASH_MAX_BYTES":"1024"}
    service=install_flash_from_env(app,auth,environ=env)
    assert service.max_entries==8 and service.max_bytes==1024
    assert service is app.state.mss_flash_service
    assert install_flash_from_env(app,auth,environ=env) is service
    with pytest.raises(ValueError):install_flash_from_env(app,auth,environ={**env,"PYWEB_FLASH_MAX_ENTRIES":"9"})
    with pytest.raises(ValueError):install_flash_from_env(FastAPI(),SimpleNamespace(spa_sessions=False,sessions=object()),environ=env)
    for key,value in (("PYWEB_PUBLIC_FLASH_KEYS","notice,notice"),("PYWEB_PUBLIC_FLASH_KEYS","__proto__"),("PYWEB_PUBLIC_FLASH_KEYS",""),("PYWEB_FLASH_MAX_ENTRIES","0"),("PYWEB_FLASH_MAX_BYTES","+1024"),("PYWEB_PUBLIC_FLASH","yes")):
        with pytest.raises(ValueError):FlashSettings.from_env({**env,key:value})
