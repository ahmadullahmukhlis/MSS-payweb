import pytest
from pyweb import deployment_environment_variable_contract as m
def schema():return {"PORT":("integer",True),"DEBUG":("boolean",False)}

def test_validate_name():
    with pytest.raises(ValueError):m.validate_name("bad")

def test_validate_schema():
    assert m.validate_schema(schema())["PORT"]==("integer",True)

def test_parse_value():
    assert m.parse_value("false","boolean") is False

def test_environment_report():
    assert m.environment_report({"PORT":"bad"},schema())["invalid"]==("PORT",)

def test_require_environment():
    with pytest.raises(RuntimeError):m.require_environment({},schema())

def test_load_environment():
    assert m.load_environment({"PORT":"8080"},schema())=={"PORT":8080}

def test_required_names():
    assert m.required_names(schema())==("PORT",)

def test_merge_schemas():
    with pytest.raises(ValueError):m.merge_schemas(schema(),{"PORT":("string",True)})

def test_schema_changes():
    assert m.schema_changes(schema(),{"PORT":("integer",True)})["removed"]==("DEBUG",)

def test_require_port():
    with pytest.raises(ValueError):m.require_port({"PORT":"65536"})
