import pytest
from pyweb.config import Settings

@pytest.mark.parametrize("raw,expected",[("true",True),("false",False),("1",True),("0",False),(" TRUE ",True)])
def test_debug_values(monkeypatch,raw,expected):
    monkeypatch.setenv("APP_DEBUG",raw)
    assert Settings.load(env_file=None).debug is expected

def test_invalid_debug_configuration(monkeypatch):
    monkeypatch.setenv("APP_DEBUG","typo")
    with pytest.raises(ValueError,match="APP_DEBUG"):Settings.load(env_file=None)
