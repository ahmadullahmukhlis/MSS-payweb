from pyweb import cache_key_tags_index as m
import pytest
def index():
    t=m.TagIndex();t.assign('a',['x','y']);t.assign('b',['x']);return t

def test_snapshot():
    assert index().snapshot()=={'a':('x','y'),'b':('x',)}

def test_assign_many():
    assert index().assign_many({'c':['z']})==1

def test_restore():
    assert m.TagIndex().restore(index().snapshot()).keys('x')==('a','b')

def test_tag_report():
    assert index().tag_report()=={'keys':2,'tags':2,'memberships':3}

def test_key_membership_report():
    assert index().key_membership_report(['a','c'])=={'a':('x','y'),'c':()}

def test_remove_many():
    assert index().remove_many(['a','c'])==1

def test_compare_and_assign():
    assert index().compare_and_assign('a',['x','y'],['z'])

def test_require_consistent():
    assert isinstance(index().require_consistent(),m.TagIndex)

def test_invalidate_budgeted():
    assert index().invalidate_budgeted(['x'],maximum=2)==('a','b')

def test_clone():
    assert index().clone().snapshot()==index().snapshot()

def test_budget_no_changes():
    t=index();before=t.snapshot()
    with pytest.raises(ValueError): t.invalidate_budgeted(['x'],maximum=1)
    assert t.snapshot()==before
