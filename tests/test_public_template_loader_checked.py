import pytest
from pyweb import template_loader as loader

@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "_ROOT", tmp_path)
    base = tmp_path / "frontends" / "sample"
    base.mkdir(parents=True)
    return base

def test_public_loader_rejects_invalid_selection(base):
    with pytest.raises(ValueError):
        loader.template_files("frontends", "-sample")

def test_public_loader_rejects_external_symlink(base, tmp_path):
    outside = tmp_path / "outside.tmpl"
    outside.write_text("outside")
    (base / "link.tmpl").symlink_to(outside)
    with pytest.raises(ValueError):
        loader.template_files("frontends", "sample")

def test_public_loader_rejects_oversize(base):
    (base / "big.tmpl").write_bytes(b"x" * 1048577)
    with pytest.raises(ValueError):
        loader.template_files("frontends", "sample")

def test_public_loader_rejects_collisions(base):
    (base / ".env.tmpl").write_text("one")
    (base / "dot_env.tmpl").write_text("two")
    with pytest.raises(ValueError):
        loader.template_files("frontends", "sample")

def test_public_loader_enforces_count(base):
    for i in range(1001):
        (base / f"{i}.tmpl").touch()
    with pytest.raises(ValueError):
        loader.template_files("frontends", "sample")
