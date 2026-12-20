import pytest
from pyweb.deployment_typed_config_file import load_typed_config,ConfigField
def run(tmp_path,raw,fields=None,**kw):
    p=tmp_path/'config.json';p.write_text(raw)
    return load_typed_config(p,{'name':ConfigField(str)} if fields is None else fields,**kw)

def test_valid(tmp_path):
    assert run(tmp_path,'{"name":"app"}')=={'name':'app'}

def test_missing(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{}')

def test_optional(tmp_path):
    assert run(tmp_path,'{}',{'name':ConfigField(str,False)})=={}

def test_unknown(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{"name":"a","other":1}')

def test_wrong_type(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{"name":1}')

def test_bool_not_int(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{"x":true}',{'x':ConfigField(int)})

def test_duplicate(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{"name":"a","name":"b"}')

def test_nonfinite(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{"x":1e999}',{'x':ConfigField(float)})

def test_byte_budget(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{"name":"a"}',max_bytes=2)

def test_invalid_schema(tmp_path):
    with pytest.raises(ValueError): run(tmp_path,'{}',{'x':ConfigField(dict)})
