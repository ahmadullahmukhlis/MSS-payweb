import pytest
from pyweb.cli_tables import *

def test_record_columns():
    assert record_columns(["Name","Status"])==("Name","Status")

def test_record_projection():
    assert record_projection([{"a":1,"b":2}],["a"])==[{"a":1}]

def test_record_filter():
    assert record_filter([{"a":1},{"a":2}],{"a":2})==[{"a":2}]

def test_record_sort():
    assert record_sort([{"a":2},{"a":1}],["a"],key="a")==[{"a":1},{"a":2}]

def test_record_page():
    assert record_page([{"a":1},{"a":2}],["a"],limit=1)["next_offset"]==1

def test_record_json():
    assert record_json([{"a":1}],["a"])=='[{"a":1}]'

def test_record_csv_cell():
    assert record_csv_cell("=1+1")=="'=1+1"

def test_record_csv():
    assert record_csv([{"a":"=1"}],["a"])=="a\r\n'=1\r\n"

def test_record_rename():
    assert record_rename([{"a":1}],["a"],{"a":"id"})==[{"id":1}]

def test_record_export():
    assert record_export([{"a":1}],["a"],format="json")=='[{"a":1}]'

def test_csv_escapes_formula():
    assert record_csv_cell("  =1")=="'  =1"
def test_record_missing_column():
    with pytest.raises(ValueError): record_projection([{"a":1}],["b"])
def test_record_budget():
    with pytest.raises(ValueError): record_projection([{"a":1},{"a":2}],["a"],maximum=1)
def test_alias_collision():
    with pytest.raises(ValueError): record_rename([{"a":1,"b":2}],["a","b"],{"a":"b"})
