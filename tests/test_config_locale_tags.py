import pytest
from pyweb.config_locale_tags import *
def test_parts(): assert locale_parts("zh-hant-tw")==("zh","Hant","TW")
def test_tag():
    assert locale_tag("PS-af")=="ps-AF"
    with pytest.raises(ValueError): locale_tag("en_US")
def test_language(): assert locale_language("en-US")=="en"
def test_script(): assert locale_script("zh-Hant-TW")=="Hant"
def test_region(): assert locale_region("es-419")=="419"
def test_fallbacks(): assert locale_fallbacks("zh-Hant-TW")==("zh-Hant-TW","zh-Hant","zh")
def test_select(): assert locale_select("ps-AF",["en","ps"])=="ps"
def test_same(): assert locale_same_language("en-US","en-GB")
def test_with_region(): assert locale_with_region("zh-Hant-TW","hk")=="zh-Hant-HK"
def test_fields(): assert locale_fields({"default":"EN-us"})=={"default":"en-US"}
