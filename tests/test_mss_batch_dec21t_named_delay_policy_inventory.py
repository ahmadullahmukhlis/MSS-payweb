from pyweb import queue_named_delay_policy as m
from datetime import datetime,timezone,timedelta
import pytest
rules={'a':m.JobDelay(5,10),'b':m.JobDelay(0,20)}
now=datetime(2026,1,1,tzinfo=timezone.utc)

def test_delay_width():
    assert m.delay_width(rules['a'])==5

def test_delay_clamp():
    assert m.delay_clamp(rules['a'],1)==5

def test_delay_contains():
    assert m.delay_contains(rules['b'],rules['a'])

def test_delay_rule_report():
    assert not m.delay_rule_report(rules['a'],1)['allowed']

def test_delay_registry_document():
    assert m.delay_registry(m.delay_registry_document(rules))==rules

def test_delay_registry_changes():
    assert m.delay_registry_changes(rules,{'a':m.JobDelay(5,9)})=={'added':(),'removed':('b',),'changed':('a',)}

def test_delay_plan_earliest():
    assert m.delay_plan_earliest(rules)=={'a':5,'b':0}

def test_delay_plan_latest():
    assert m.delay_plan_latest(rules)=={'a':10,'b':20}

def test_delay_target_plan():
    assert m.delay_target_plan(rules,{'a':now+timedelta(seconds=6)},now=now)=={'a':6}

def test_delay_plan_report():
    assert m.delay_plan_report(rules,{'a':1,'b':2})=={'allowed':{'b':2},'denied':('a',)}

def test_bad_target():
    with pytest.raises(ValueError): m.delay_target_plan(rules,{'a':now},now=now)
