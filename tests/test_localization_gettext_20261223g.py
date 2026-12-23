import pytest
from pyweb.localization_gettext import GettextCatalogs,locale_name,domain_name
def test_fallback(tmp_path):
    c=GettextCatalogs(tmp_path)
    assert c.gettext("fr","hello")=="hello"
    assert c.ngettext("fr","one","many",2)=="many"
    assert c.pgettext("fr","ctx","hello")=="hello"
    assert c.npgettext("fr","ctx","one","many",1)=="one"
    c.reload("fr")
    c.clear()
def test_path(tmp_path):
    with pytest.raises(ValueError):GettextCatalogs(tmp_path).path("../x")
    assert locale_name("en_US")=="en-us"
    with pytest.raises(ValueError):domain_name("a/b")
