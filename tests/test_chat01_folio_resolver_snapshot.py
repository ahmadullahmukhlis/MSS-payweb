import pytest
from fastapi import HTTPException
from pyweb.folio_binding import bound_pages,slug_parameter

def test_callbacks(tmp_path,monkeypatch):
    import pyweb.folio_binding as m
    monkeypatch.setattr(m,"discover_pages",lambda root:[])
    with pytest.raises(TypeError):bound_pages(tmp_path,authorize=None,bindings={})
    with pytest.raises(ValueError):bound_pages(tmp_path,authorize=lambda *a:True,bindings=[])

def test_slug():
    with pytest.raises(HTTPException):slug_parameter("a"*121)
