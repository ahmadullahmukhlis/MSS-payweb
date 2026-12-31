import pytest
from pyweb import scaffold
from pyweb.security import Encryption


def test_invalid_generated_key_does_not_leave_partial_project(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(Encryption,"key",staticmethod(lambda:"invalid"))
    with pytest.raises((ValueError,TypeError)):
        scaffold.new_project("demo","api")
    assert not (tmp_path/"demo").exists()


def test_ambiguous_key_placeholder_rejected_before_writes(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(scaffold.BASE,".env.example","APP_KEY=\nAPP_KEY=\n")
    with pytest.raises(ValueError,match="ambiguous APP_KEY"):
        scaffold.new_project("demo","api")
    assert not (tmp_path/"demo").exists()
