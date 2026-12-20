import pytest
from pyweb.monitoring_benchmark_relative_gate import compare_benchmark_suite
def row(median=1,p95=2,samples=10): return dict(median_seconds=median,p95_seconds=p95,samples=samples)
def test_ready(): assert compare_benchmark_suite({"a":row()},{"a":row()})["ready"]
def test_failure(): assert compare_benchmark_suite({"a":row()},{"a":row(2,3)})["failed"]==("a",)
def test_policy(): assert compare_benchmark_suite({"a":row()},{"a":row(2,3)},policies={"a":{"max_ratio":2}})["ready"]
def test_noise(): assert compare_benchmark_suite({"a":row()},{"a":row(1.2,2.2)},policies={"a":{"noise_seconds":.2}})["ready"]
def test_order(): assert list(compare_benchmark_suite({"b":row(),"a":row()},{"b":row(),"a":row()})["cases"])==["a","b"]
def test_count(): assert compare_benchmark_suite({"a":row()},{"a":row()})["total"]==1
def test_mismatch():
    with pytest.raises(ValueError): compare_benchmark_suite({"a":row()},{"b":row()})
def test_unknown_policy():
    with pytest.raises(ValueError): compare_benchmark_suite({"a":row()},{"a":row()},policies={"b":{}})
def test_invalid_policy():
    with pytest.raises(ValueError): compare_benchmark_suite({"a":row()},{"a":row()},policies={"a":{"other":1}})
def test_budget():
    with pytest.raises(ValueError): compare_benchmark_suite({"a":row(),"b":row()},{"a":row(),"b":row()},maximum=1)
