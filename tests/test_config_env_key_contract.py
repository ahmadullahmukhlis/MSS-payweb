import pytest
from pyweb.config_env_key_contract import *
def test_key():
    assert env_key("APP_ENV")=="APP_ENV"
    with pytest.raises(ValueError): env_key("app-env")
def test_namespace(): assert env_namespace("APP","ENV")=="APP_ENV"
def test_has(): assert env_has_namespace("APP_ENV","APP") and not env_has_namespace("APPS_ENV","APP")
def test_strip(): assert env_strip_namespace("APP_ENV","APP")=="ENV"
def test_keys(): assert env_keys({"A":1})==("A",)
def test_select(): assert env_select({"APP_ENV":"prod","OTHER":"x"},"APP")=={"ENV":"prod"}
def test_attach(): assert env_attach({"ENV":"prod"},"APP")=={"APP_ENV":"prod"}
def test_missing(): assert env_missing({"A":1},["A","B"])==("B",)
def test_require():
    with pytest.raises(ValueError): env_require({},["A"])
def test_unknown(): assert env_unknown({"A":1,"B":2},["A"])==("B",)
