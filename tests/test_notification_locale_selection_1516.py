import pytest
from pyweb.notification_locale_selection import resolve_locale
def test_locale():
    a=["en","ps","fa-AF"]
    assert resolve_locale("PS",a,default="en")=="ps"
    assert resolve_locale("fa_AF",a,default="en")=="fa-AF"
    assert resolve_locale("ps-AF",a,default="en")=="ps"
    assert resolve_locale(None,a,default="en")=="en"
    assert resolve_locale("de",a,default="en")=="en"
    with pytest.raises(ValueError): resolve_locale("ps",a,default="de")
