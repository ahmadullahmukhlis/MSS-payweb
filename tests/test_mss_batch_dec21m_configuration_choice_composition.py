from pyweb import config_choice_list as m
import pytest

allowed=['a','b','c']

def test_choice_intersection():
    assert m.choice_intersection('b,a','a,c',allowed)==('a',)

def test_choice_difference():
    assert m.choice_difference('b,a','a,c',allowed)==('b',)

def test_choice_complement():
    assert m.choice_complement('b',allowed)==('a','c')

def test_choice_contains_all():
    assert m.choice_contains_all('b,a',allowed,['a'])

def test_choice_contains_any():
    assert m.choice_contains_any('b',allowed,['a','b'])

def test_choice_contains_none():
    assert m.choice_contains_none('b',allowed,['a'])

def test_choice_count_range():
    assert m.choice_count_range('b,a',allowed,minimum=2)==('b','a')

def test_choice_require_one():
    assert m.choice_require_one('b',allowed)=='b'

def test_choice_require_none():
    assert m.choice_require_none('a',allowed,['b'])==('a',)

def test_choice_report():
    assert m.choice_report('a',allowed,required=['b'])=={'selected':('a',),'count':1,'missing_required':('b',),'valid':False}

def test_choice_policy_rejects():
    with pytest.raises(ValueError): m.choice_require_one('a,b',allowed)
    with pytest.raises(ValueError): m.choice_require_none('a',allowed,['a'])
