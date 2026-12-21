import pytest
from pyweb import api_sort_parameters as s
A=("id","name","age")
def test_format(): assert s.format_sort([s.SortField("id",True)],A)=="-id"
def test_reverse(): assert s.sort_reverse("name,-age",A)=="-name,age"
def test_append(): assert s.sort_append("-id","id,name",A)=="-id,name"
def test_remove(): assert s.sort_remove("name,-id",["name"],A)=="-id"
def test_direction(): assert s.sort_direction("-id","id",A)=="desc"
def test_toggle(): assert s.sort_toggle("-id","id",A)=="id" and s.sort_toggle("","name",A)=="name"
def test_tie(): assert s.sort_require_tiebreaker("name","id",A)=="name,id"
def test_records():
    rows=[{"id":2,"name":"a"},{"id":1,"name":"b"},{"id":3,"name":"a"}]
    assert [r["id"] for r in s.sort_records(rows,"name,-id",A)]==[3,2,1]
    with pytest.raises(ValueError): s.sort_records(rows,"age",A)
def test_projection(): assert s.sort_projection("-age,id",A)==("age","id")
def test_report(): assert s.sort_schema_report("-id",A)==({"field":"id","direction":"desc","priority":1},)
