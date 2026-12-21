from pyweb import event_payload_projection as m
import pytest
s=m.projection_schema(['id','label'],required=['id'])
p={'id':1,'label':'a','secret':'x'}

def test_projection_optional_fields():
    assert m.projection_optional_fields(s)==('label',)

def test_projection_missing_required():
    assert m.projection_missing_required({},s)==('id',)

def test_projection_unknown_fields():
    assert m.projection_unknown_fields(p,s)==('secret',)

def test_projection_strict():
    assert m.projection_strict({'id':1},s)=={'id':1}

def test_projection_without():
    assert m.projection_without(s,['label'])==m.projection_schema(['id'],required=['id'])

def test_projection_require_fields():
    assert m.projection_require_fields(s,['label'])['required']==('id','label')

def test_projection_schema_diff():
    assert m.projection_schema_diff(s,m.projection_require_fields(s,['label']))['new_required']==('label',)

def test_projection_rename_schema():
    assert m.projection_rename_schema(s,{'id':'key'})['required']==('key',)

def test_project_schema_batch():
    assert m.project_schema_batch([p,p],s)==({'id':1,'label':'a'},)*2

def test_projection_admission_report():
    assert m.projection_admission_report(p,s)=={'missing':(),'unknown':('secret',),'valid':False}

def test_denials():
    with pytest.raises(ValueError): m.projection_strict(p,s)
    with pytest.raises(ValueError): m.projection_without(s,['id'])
