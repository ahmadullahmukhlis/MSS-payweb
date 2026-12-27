import pytest
from pyweb import template_loader
@pytest.mark.parametrize("paths",[[[]],["a","a"],[]])
def test_required_preflight(monkeypatch,paths):
    monkeypatch.setattr(template_loader,"checked_templates",lambda *a,**k:pytest.fail("unexpected load"))
    with pytest.raises(ValueError):template_loader.require_template_files("frontends",paths)
