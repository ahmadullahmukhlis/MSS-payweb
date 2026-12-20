import pytest
from pyweb import inertia_page_prop_projection as m
def record():return {"name":"A","id":1,"secret":"hidden"}

def test_validate_fields():
    with pytest.raises(ValueError):m.validate_fields(["__proto__"])

def test_missing_fields():
    assert m.missing_fields(record(),["name","age"])==("age",)

def test_checked_projection():
    assert m.checked_projection(record(),["id"])=={"id":1}

def test_optional_projection():
    assert m.optional_projection(record(),["age"],default=0)=={"age":0}

def test_rename_projection():
    assert m.rename_projection(record(),{"id":"identifier"})=={"identifier":1}

def test_project_records():
    assert m.project_records([record()],["id"])==[{"id":1}]

def test_projection_report():
    assert m.projection_report(record(),["name"])["excluded_count"]==2

def test_merge_projections():
    with pytest.raises(ValueError):m.merge_projections({"a":1},{"a":2})

def test_project_groups():
    assert m.project_groups(record(),{"public":["name"]})=={"public":{"name":"A"}}

def test_projection_json():
    assert m.projection_json(record(),["id"])=='{"id":1}'
