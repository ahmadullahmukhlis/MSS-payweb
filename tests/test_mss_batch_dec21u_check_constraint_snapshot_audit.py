from pyweb import database_check_constraint_inventory as m
import pytest
rows=[{'name':'positive','expression':'amount > 0'},{'name':None,'expression':'id > 0'}]

def test_validate_check_rows():
    assert len(m.validate_check_rows(rows))==2

def test_check_names():
    assert m.check_names(rows)==('positive',)

def test_check_expression():
    assert m.check_expression(rows,'positive')=='amount > 0'

def test_check_count():
    assert m.check_count(rows)==2

def test_check_expression_groups():
    assert m.check_expression_groups(rows)['id > 0']==(None,)

def test_check_digest():
    assert m.check_digest(rows)==m.check_digest(rows[::-1])

def test_check_require_inventory():
    assert m.check_require_inventory(rows,{'positive':'amount > 0'})==tuple(rows)

def test_check_inventory_diff():
    assert m.check_inventory_diff(rows,rows[:1])['unnamed_changed']

def test_check_batch_inventory():
    assert m.check_batch_inventory(None,[])=={}

def test_check_release_gate():
    assert not m.check_release_gate(rows,{'positive':'amount > 0'})
