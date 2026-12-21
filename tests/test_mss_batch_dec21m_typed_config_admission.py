from pyweb import config_required_keys as m
import pytest

def test_config_present():
    assert m.config_present({'A':0,'B':' '},['A','B'])==('A',)

def test_config_has_required():
    assert m.config_has_required({'A':False},['A'])

def test_config_only():
    assert m.config_only({'A':1,'B':2},['A'])=={'A':1}

def test_config_without():
    assert m.config_without({'A':1,'B':2},['A'])=={'B':2}

def test_config_defaults_missing():
    assert m.config_defaults_missing({'A':None},{'A':1,'B':2})=={'A':None,'B':2}

def test_config_require_known():
    assert m.config_require_known({'A':'1'},{'A':int})=={'A':'1'}

def test_config_typed_subset():
    assert m.config_typed_subset({'A':'1'},{'A':int,'B':int},['A'])=={'A':1}

def test_config_validate_optional():
    assert m.config_validate_optional({'A':'bad'},{'A':int,'B':int})=={'A':'invalid'}

def test_config_merge_schema():
    assert m.config_merge_schema({'A':int},{'B':str})=={'A':int,'B':str}

def test_config_typed_with_optional():
    assert m.config_typed_with_optional({'A':'1','B':'2'},{'A':int},{'B':int})=={'A':1,'B':2}

def test_optional_unknown_rejected():
    with pytest.raises(ValueError): m.config_typed_with_optional({'A':1,'X':2},{'A':int},{})
