from pyweb import scheduler_execution_history as m
import pytest
rows=[{'id':'a','state':'completed','started':1,'finished':3},{'id':'b','state':'failed','started':2,'finished':4}]

def test_history_sample_validate():
    assert m.history_sample_validate(rows)==tuple(rows)

def test_history_sample_percentile():
    assert m.history_sample_percentile(rows,95)==2

def test_history_slo_policy():
    assert m.history_slo_policy()['minimum_samples']==1

def test_history_sample_slo():
    assert m.history_sample_slo(rows,m.history_slo_policy())['issues']==('success',)

def test_history_window_slo():
    assert _window()['terminal']==2

def test_history_sample_require_slo():
    assert m.history_sample_require_slo(rows,m.history_slo_policy(minimum_success=.5))['ready']

def test_history_sample_overlap():
    assert m.history_sample_overlap(rows)==2

def test_history_sample_require_overlap():
    assert m.history_sample_require_overlap(rows,2)==2

def test_history_sample_digest():
    assert len(m.history_sample_digest(rows))==64

def test_history_sample_verify():
    assert m.history_sample_verify(rows,m.history_sample_digest(rows))==tuple(rows)

def _window():
    from unittest.mock import patch
    with patch.object(m,'history_window',return_value=tuple(rows)):
        return m.history_window_slo(None,'a',m.history_slo_policy())
