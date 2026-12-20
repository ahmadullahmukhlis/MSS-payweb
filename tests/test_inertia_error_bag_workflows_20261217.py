import pytest
from pyweb import inertia_validation_error_bag_adapter as m
def errors():return {"email":"Required","name":"Too short"}

def test_validate_bags():
    with pytest.raises(ValueError):m.validate_bags({"a":errors()},max_total=1)

def test_merge_bags():
    assert m.merge_bags({"a":{"x":"bad"}},{"a":{"y":"bad"}})=={"a":{"x":"bad","y":"bad"}}

def test_select_bag():
    assert m.select_bag({"a":errors()},"b")=={}

def test_select_fields():
    assert m.select_fields(errors(),["email"])=={"email":"Required"}

def test_field_names():
    assert m.field_names(errors())==("email","name")

def test_error_count():
    assert m.error_count({"a":errors()})==2

def test_nonempty_bags():
    assert m.nonempty_bags({"a":errors(),"b":{}})==("a",)

def test_without_fields():
    assert m.without_fields(errors(),["name"])=={"email":"Required"}

def test_bag_report():
    assert m.bag_report({"a":errors()})["total"]==2

def test_bag_json():
    with pytest.raises(ValueError):m.bag_json({"a":errors()},max_bytes=1)
