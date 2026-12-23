import pytest
from pyweb import validation_mapping_keys as m

def test_alias_schema():
    assert m.alias_schema(['name'],{'displayName':'name'})=={'displayName':'name'}

def test_normalize_aliases():
    with pytest.raises(ValueError):m.normalize_aliases({'name':'a','displayName':'a'},['name'],{'displayName':'name'})

def test_typed_field_schema():
    assert m.typed_field_schema({'count':int})=={'count':int}

def test_typed_field_errors():
    assert m.typed_field_errors({'count':True},{'count':int})=={'count':'invalid-type'}

def test_normalize_typed_document():
    assert m.normalize_typed_document({'n':1},required=['count'],aliases={'n':'count'},types={'count':int})=={'count':1}

def test_normalize_typed_batch():
    assert m.normalize_typed_batch([{'x':1}],required=['x'])==({'x':1},)

def test_rename_document_fields():
    assert m.rename_document_fields({'a':1,'b':2},{'a':'b','b':'a'})=={'a':2,'b':1}

def test_require_field_values():
    with pytest.raises(ValueError):m.require_field_values({'x':True},{'x':[1]})

def test_normalize_authorized_document():
    with pytest.raises(PermissionError):m.normalize_authorized_document({'x':1},actor=1,authorize=lambda *a:False,required=['x'])

def test_normalize_patch_document():
    assert m.normalize_patch_document({'n':None},fields=['name'],aliases={'n':'name'},types={'name':type(None)})=={'name':None}
