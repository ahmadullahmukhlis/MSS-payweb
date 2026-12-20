import pytest
from pyweb.monitoring_histogram_merge import histogram_summary
def row(counts=(1,3,4),total=6): return dict(bounds=[1,2],cumulative_counts=list(counts),count=counts[-1],sum_seconds=total)
def test_count(): assert histogram_summary([row(),row()])["count"]==8
def test_buckets(): assert histogram_summary([row()])["bucket_counts"]==[1,2,1]
def test_mean(): assert histogram_summary([row()])["mean_seconds"]==1.5
def test_lower_quantile(): assert histogram_summary([row()],quantiles=[.25])["quantiles"][0]["upper_seconds"]==1
def test_middle_quantile(): assert histogram_summary([row()],quantiles=[.5])["quantiles"][0]["upper_seconds"]==2
def test_overflow(): assert histogram_summary([row()],quantiles=[1])["quantiles"][0]["upper_seconds"] is None
def test_empty():
    x=histogram_summary([row((0,0,0),0)])
    assert x["mean_seconds"] is None and all(v["upper_seconds"] is None for v in x["quantiles"])
@pytest.mark.parametrize("values",[[0],[True],[.5,.5]])
def test_bad_quantiles(values):
    with pytest.raises(ValueError): histogram_summary([row()],quantiles=values)
