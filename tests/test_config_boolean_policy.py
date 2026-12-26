import pytest
from pyweb.config_boolean_policy import *

def test_value():
    assert boolean_value("YES") is True
    with pytest.raises(ValueError): boolean_value(1)
def test_optional(): assert optional_boolean(None) is None
def test_override(): assert boolean_override(True,"off") is False
def test_layers(): assert boolean_layers(False,["on",None]) is True
def test_fields(): assert boolean_fields({"a":"off"},{"a":True})=={"a":False}
def test_enabled():
    with pytest.raises(ValueError): require_enabled(False)
def test_disabled():
    with pytest.raises(ValueError): require_disabled(True)
def test_changes(): assert boolean_changes({"a":"on"},{"a":"off"})=={"a":(True,False)}
def test_format(): assert format_boolean("no")=="false"
def test_inventory(): assert boolean_inventory({"a":True,"b":False})=={"enabled":("a",),"disabled":("b",)}
