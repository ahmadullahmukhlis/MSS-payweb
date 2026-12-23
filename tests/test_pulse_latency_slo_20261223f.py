import pytest
from pyweb import pulse_histogram as m
H={'samples':4,'minutes':60,'buckets':[{'above_ms':None,'through_ms':100,'requests':2},{'above_ms':100,'through_ms':500,'requests':1},{'above_ms':500,'through_ms':None,'requests':1}]}

def test_histogram_validate():
    assert m.histogram_validate(H)==H

def test_histogram_cumulative():
    assert m.histogram_cumulative(H)[1]['requests']==3

def test_histogram_quantile_bucket():
    assert m.histogram_quantile_bucket(H,.5)['through_ms']==100

def test_histogram_percentiles():
    assert m.histogram_percentiles(H)['0.95']['through_ms'] is None

def test_histogram_at_boundary():
    assert m.histogram_at_boundary(H,500)==3

def test_histogram_slo():
    assert m.histogram_slo(H,500,target=.75)['passed']

def test_histogram_merge():
    assert m.histogram_merge([H,H])['samples']==8

def test_histogram_overflow():
    assert m.histogram_overflow(H)==1

def test_route_histograms():
    with pytest.raises(PermissionError): m.route_histograms(None,'u',['/'],lambda a,r:False)

def test_latency_slo_report():
    assert m.latency_slo_report(None,'u',[],lambda a,r:True,threshold=100)=={}
