from pyweb.text_field_intake import *
import pytest

def test_text_field_policy():
    assert text_field_policy({"name":{"required":True}})["name"]["required"]

def test_text_form_normalize():
    assert text_form_normalize({"name":" a "},{"name":{"strip":True}})=={"name":"a"}

def test_text_form_errors():
    assert text_form_errors({},{"name":{"required":True}})=={"name":"required"}

def test_text_form_defaults():
    assert text_form_defaults({},{"name":{}},{"name":"a"})=={"name":"a"}

def test_text_form_transform():
    assert text_form_transform({"name":"a"},{"name":{}},{"name":str.upper})=={"name":"A"}

def test_text_form_require_patterns():
    assert text_form_require_patterns({"n":"123"},{"n":{}},{"n":r"[0-9]+"})=={"n":"123"}

def test_text_form_select():
    assert text_form_select({"a":"1","b":"2"},{"a":{},"b":{}},["a"])=={"a":"1"}

def test_text_form_report():
    assert text_form_report({"a":"é"},{"a":{}})["bytes"]==2

def test_text_form_rename():
    assert text_form_rename({"a":"1"},{"a":{}},{"a":"name"})=={"name":"1"}

def test_text_form_batch():
    assert text_form_batch([{"a":"1"}],{"a":{}})==({"a":"1"},)
