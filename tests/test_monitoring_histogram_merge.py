import pytest
from pyweb.monitoring_histogram_merge import merge_histograms
from pyweb.monitoring_bounded_latency_histogram import LatencyHistogram
def snap(*values):
    h=LatencyHistogram((1,2))
    for v in values: h.observe(v)
    return h.snapshot()

def test_merge_counts():
    assert merge_histograms([snap(.5),snap(3)])['cumulative_counts']==[1,1,2]

def test_merge_sum():
    assert merge_histograms([snap(.5),snap(3)])['sum_seconds']==3.5

def test_empty_samples():
    assert merge_histograms([snap()])['count']==0

def test_single():
    assert merge_histograms([snap(2)])==snap(2)

def test_mismatch():
    with pytest.raises(ValueError): merge_histograms([snap(),LatencyHistogram((3,)).snapshot()])

def test_nonmonotonic():
    s=snap(1);s['cumulative_counts']=[1,0,1]
    with pytest.raises(ValueError): merge_histograms([s])

def test_wrong_count():
    s=snap();s['count']=1
    with pytest.raises(ValueError): merge_histograms([s])

def test_nonfinite():
    s=snap();s['sum_seconds']=float('inf')
    with pytest.raises(ValueError): merge_histograms([s])

def test_empty_inventory():
    with pytest.raises(ValueError): merge_histograms([])

def test_bounded():
    with pytest.raises(ValueError): merge_histograms([snap(),snap()],maximum=1)
