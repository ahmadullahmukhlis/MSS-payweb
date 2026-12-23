from pyweb.monitoring_bounded_latency_histogram import *
def sample():
    h=LatencyHistogram((1,2))
    h.observe(0.5)
    h.observe(1.5)
    h.observe(3)
    return h
def test_histogram_count():
    assert histogram_count(sample()) == 3

def test_histogram_mean():
    assert histogram_mean(sample()) == 5/3

def test_histogram_bucket_counts():
    assert histogram_bucket_counts(sample()) == (1,1,1)

def test_histogram_percentile_bound():
    assert histogram_percentile_bound(sample(),50) == 2

def test_histogram_overflow():
    assert histogram_overflow(sample()) == 1

def test_histogram_reset():
    assert histogram_count(histogram_reset(sample())) == 0

def test_histogram_observe_many():
    assert histogram_count(histogram_observe_many(sample(),[1,2])) == 5

def test_histogram_merge():
    assert histogram_count(histogram_merge(sample(),sample())) == 6

def test_histogram_fraction_within():
    assert histogram_fraction_within(sample(),2) == 2/3

def test_histogram_slo():
    assert histogram_slo(sample(),2,target=0.5)["met"]
