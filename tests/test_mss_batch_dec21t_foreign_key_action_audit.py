from pyweb import database_foreign_key_action_contract as m
import pytest
rows={('a',):{'ondelete':'CASCADE','onupdate':'NO ACTION'},('b',):{'ondelete':'RESTRICT','onupdate':'CASCADE'}}

def test_action_count():
    assert m.action_count(rows)==2

def test_action_for_columns():
    assert m.action_for_columns(rows,['a'])['ondelete']=='CASCADE'

def test_action_update_cascades():
    assert m.action_update_cascades(rows)==(('b',),)

def test_action_select_columns():
    assert m.action_select_columns(rows,'a')=={('a',):rows[('a',)]}

def test_action_composite_keys():
    assert m.action_composite_keys(rows)==()

def test_action_missing_keys():
    assert m.action_missing_keys(rows,[['c']])==(('c',),)

def test_action_require_exact():
    assert m.action_require_exact(rows,rows)==rows

def test_action_policy_report():
    assert not m.action_policy_report(rows,allowed_delete=['RESTRICT'],allowed_update=['CASCADE','NO ACTION'])['valid']

def test_action_diff_report():
    assert m.action_diff_report(rows,{('a',):rows[('a',)]})['removed']==(('b',),)

def test_action_require_no_update_cascades():
    assert m.action_require_no_update_cascades({('a',):rows[('a',)]})=={('a',):rows[('a',)]}

def test_denial():
    with pytest.raises(ValueError): m.action_require_no_update_cascades(rows)
