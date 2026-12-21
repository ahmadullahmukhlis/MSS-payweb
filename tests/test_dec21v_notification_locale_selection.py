import pytest
from pyweb import notification_locale_selection as l

def test_require():
    assert l.locale_require("ps-AF",["ps_AF"])=="ps_AF"
    with pytest.raises(ValueError):
        l.locale_require("ps",["en"])

def test_common():
    assert l.locale_common(["en","ps_AF"],["ps-af"])==("ps_AF",)

def test_union():
    assert set(l.locale_union(["en"],["ps"]))=={"en","ps"}

def test_exclude():
    assert l.locale_exclude(["en","ps"],["PS"])==("en",)

def test_language():
    assert l.locale_language("ps_AF")=="ps"

def test_same_language():
    assert l.locale_same_language("en-US","en-GB")

def test_catalog():
    assert l.locale_payload_catalog({"PS_AF":{"title":"x"}},required=["ps-af"])=={"ps-af":{"title":"x"}}

def test_plan():
    assert l.localized_delivery_plan({"en":"hello","ps":"salam"},[("a","ps-AF")],default="en")=={"a":{"locale":"ps","payload":"salam"}}

def test_groups():
    assert l.localized_delivery_groups({"en":"hi"},[("a","de"),("b",None)],default="en")=={"en":("a","b")}

def test_render():
    assert l.localized_render({"en":"hi"},["en"],str.upper,default="en")=={"locale":"en","payload":"HI"}
