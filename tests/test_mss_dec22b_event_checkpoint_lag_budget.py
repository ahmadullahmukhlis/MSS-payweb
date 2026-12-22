from pyweb import event_consumer_checkpoint as m
import pytest
rows=[m.ConsumerCheckpoint('a',3),m.ConsumerCheckpoint('b',5)]

def test_checkpoint_lag_policy():
    assert m.checkpoint_lag_policy({'a':2})=={'a':2}

def test_checkpoint_lag_violations():
    assert m.checkpoint_lag_violations(rows,5,{'a':1,'b':0})=={'a':1}

def test_checkpoint_require_lag_budget():
    assert len(m.checkpoint_require_lag_budget(rows,5,{'a':2,'b':0}))==2

def test_checkpoint_lag_budget_report():
    assert m.checkpoint_lag_budget_report(rows,5,{'a':2,'b':0})['ready']

def test_checkpoint_lag_priority():
    assert m.checkpoint_lag_priority(rows,5)==('a','b')

def test_checkpoint_retention_safe():
    assert m.checkpoint_retention_safe(rows,2,keep=1)

def test_checkpoint_require_retention():
    assert m.checkpoint_require_retention(rows,2,keep=1)==2

def test_checkpoint_inventory_digest():
    assert m.checkpoint_inventory_digest(rows)==m.checkpoint_inventory_digest(rows[::-1])

def test_checkpoint_inventory_verify():
    assert len(m.checkpoint_inventory_verify(rows,m.checkpoint_inventory_digest(rows)))==2

def test_checkpoint_require_progress():
    assert m.checkpoint_require_progress(rows,[rows[0].advance(4),rows[1]])=={'a':1}
