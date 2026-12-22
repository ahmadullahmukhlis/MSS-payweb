from pyweb import queue_handler_latency_metrics as m
import pytest
rows=[{'handler':'a','outcome':'completed','seconds':1},{'handler':'a','outcome':'failed','seconds':3}]

def test_latency_slo():
    assert m.latency_slo(p95=2,failure_rate=.1)['min_samples']==1

def test_latency_slo_report():
    assert m.latency_slo_report(rows,m.latency_slo(p95=2,failure_rate=.1))['issues']==('latency','failure_rate')

def test_latency_slo_require():
    assert m.latency_slo_require(rows,m.latency_slo(p95=3,failure_rate=.5))['ready']

def test_latency_slo_fleet():
    assert m.latency_slo_fleet(rows,{'a':m.latency_slo(p95=3,failure_rate=.5)})['a']['ready']

def test_latency_slo_failures():
    assert m.latency_slo_failures(rows,{'a':m.latency_slo(p95=2,failure_rate=.5)})==('a',)

def test_latency_slo_gate():
    assert m.latency_slo_gate(rows,{'a':m.latency_slo(p95=3,failure_rate=.5)})['a']['ready']

def test_latency_histogram():
    assert m.latency_histogram(rows,[1,2])['overflow']==1

def test_latency_by_outcome():
    assert m.latency_by_outcome(rows)['failed']['mean']==3

def test_latency_budget_remaining():
    assert m.latency_budget_remaining(rows,5)==1

def test_latency_require_budget():
    assert m.latency_require_budget(rows,5)==1
