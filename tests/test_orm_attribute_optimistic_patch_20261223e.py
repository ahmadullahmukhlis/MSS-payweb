import pytest
from pyweb import orm_attribute_changes as m
@pytest.fixture
def tracker():return m.AttributeChanges({'a':1,'b':{'x':2}})

def test_attribute_patch(tracker):
    assert m.attribute_patch(tracker,{'a':True})['a']['after'] is True

def test_validate_attribute_patch(tracker):
    with pytest.raises(ValueError):m.validate_attribute_patch({'a':{}})

def test_attribute_patch_conflicts(tracker):
    patch=m.attribute_patch(tracker,{'a':3,'b':{'x':2}});assert m.attribute_patch_conflicts({'a':2},patch)==('a',)

def test_apply_attribute_patch(tracker):
    assert m.apply_attribute_patch({'a':1,'b':{'x':2}},m.attribute_patch(tracker,{'a':3}))=={'a':3}

def test_reverse_attribute_patch(tracker):
    p=m.attribute_patch(tracker,{'a':2});assert m.apply_attribute_patch({'a':2},m.reverse_attribute_patch(p))=={'a':1,'b':{'x':2}}

def test_select_attribute_patch(tracker):
    p=m.attribute_patch(tracker,{'a':2});assert tuple(m.select_attribute_patch(p,['a']))==('a',)

def test_authorize_attribute_patch(tracker):
    with pytest.raises(PermissionError):m.authorize_attribute_patch(m.attribute_patch(tracker,{'a':2}),actor='u',authorize=lambda *a:False)

def test_apply_authorized_patch(tracker):
    assert m.apply_authorized_patch({'a':1,'b':{'x':2}},m.attribute_patch(tracker,{'a':2}),actor='u',authorize=lambda *a:True)=={'a':2}

def test_attribute_patch_summary(tracker):
    assert m.attribute_patch_summary(m.attribute_patch(tracker,{'a':2,'c':3}))=={'added':('c',),'removed':('b',),'updated':('a',)}

def test_attribute_commit_patch(tracker):
    p=m.attribute_patch(tracker,{'a':3});m.attribute_commit_patch(tracker,{'a':3},p);assert not tracker.changed({'a':3})
