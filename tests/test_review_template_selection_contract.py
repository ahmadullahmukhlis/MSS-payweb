import pytest
from pyweb import template_loader

@pytest.mark.parametrize("paths",[[],[[]],["a","a"],[""]])
def test_invalid_selection_before_loading(monkeypatch,paths):
    def fail(*args,**kwargs):pytest.fail("unexpected template load")
    monkeypatch.setattr(template_loader,"checked_templates",fail)
    with pytest.raises(ValueError):template_loader.select_templates("frontends",paths)
