import pytest
from pyweb import quality

def test_quality_timeout(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").touch()
    monkeypatch.setattr(quality, "find_spec", lambda name: True)
    def run(*args, **kwargs):
        assert kwargs["timeout"] == 15
        return type("Result", (), {"returncode": 0})()
    monkeypatch.setattr(quality.subprocess, "run", run)
    assert quality.run_quality("lint", root=tmp_path, timeout=15) == 0
    with pytest.raises(ValueError):
        quality.run_quality("lint", root=tmp_path, timeout=0)
