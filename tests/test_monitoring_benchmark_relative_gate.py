import pytest
from pyweb.monitoring_benchmark_relative_gate import compare_benchmarks
def row(m=1,p=2,n=20): return dict(samples=n,median_seconds=m,p95_seconds=p)

def test_unchanged():
    assert compare_benchmarks(row(),row())['ready']

def test_improvement():
    assert compare_benchmarks(row(),row(.5,1))['ready']

def test_median_regression():
    assert compare_benchmarks(row(),row(1.2,2))['failed']==('median_seconds',)

def test_tail_regression():
    assert compare_benchmarks(row(),row(1,3))['failed']==('p95_seconds',)

def test_noise_allowance():
    assert compare_benchmarks(row(0,0),row(.01,.02),noise_seconds=.02)['ready']

def test_sample_mismatch():
    with pytest.raises(ValueError): compare_benchmarks(row(),row(n=10))

def test_invalid_order():
    with pytest.raises(ValueError): compare_benchmarks(row(),row(3,2))

def test_nan():
    with pytest.raises(ValueError): compare_benchmarks(row(),row(float('nan')))

def test_bad_ratio():
    with pytest.raises(ValueError): compare_benchmarks(row(),row(),max_ratio=.9)

def test_negative_noise():
    with pytest.raises(ValueError): compare_benchmarks(row(),row(),noise_seconds=-1)
