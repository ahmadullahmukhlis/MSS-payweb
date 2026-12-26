import pytest
from pyweb.collection_running_aggregates import running_paired_statistics

def test_positive_and_negative():
    a = running_paired_statistics([1,2,3], [2,4,6])[-1]
    assert a["covariance"] == pytest.approx(4/3)
    assert a["correlation"] == pytest.approx(1)
    assert running_paired_statistics([1,2,3], [6,4,2])[-1]["correlation"] == pytest.approx(-1)

def test_sample_and_constant():
    rows = running_paired_statistics([1,2], [4,4], sample=True)
    assert rows[0]["covariance"] is None
    assert rows[1]["variance_x"] == .5
    assert rows[1]["correlation"] is None

@pytest.mark.parametrize("left,right,options", [([1],[1,2],{}), ([float("nan")],[1],{}), ([1,2],[1,2],{"maximum":1}), ([True],[1],{})])
def test_invalid(left,right,options):
    with pytest.raises(ValueError):
        running_paired_statistics(left,right,**options)
