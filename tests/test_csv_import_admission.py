import pytest
from pyweb.csv_import_admission import admit_csv

def run(text, **kwargs):
    return admit_csv(text, header=["id", "name"], **kwargs)

def test_valid_records():
    assert run('id,name\n1,Alice\n') == [{'id': '1', 'name': 'Alice'}]

def test_quoted_delimiter():
    assert run('id,name\n1,"A,B"\n')[0]['name'] == 'A,B'

def test_header_only():
    assert run('id,name\n', max_rows=0) == []

def test_header_order():
    with pytest.raises(ValueError): run('name,id\nA,1')

def test_row_width():
    with pytest.raises(ValueError): run('id,name\n1')

def test_row_budget():
    with pytest.raises(ValueError): run('id,name\n1,A\n2,B', max_rows=1)

def test_byte_budget():
    with pytest.raises(ValueError): run('id,name\n1,A', max_bytes=8, max_cell_bytes=4)

def test_cell_budget():
    with pytest.raises(ValueError): run('id,name\n1,é', max_cell_bytes=1)

def test_blank_policy():
    with pytest.raises(ValueError): run('id,name\n1,', allow_blank=False)

def test_malformed_quote():
    with pytest.raises(ValueError): run('id,name\n1,"open')
