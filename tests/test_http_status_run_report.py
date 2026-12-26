import pytest
from pyweb.http_status_classification import status_failure_streaks

def test_runs():
    report=status_failure_streaks([200,500,502,200,404,503],minimum=2)
    assert report["runs"]==[{"start":1,"end":3,"length":2},{"start":4,"end":6,"length":2}]
    assert report["errors"]==4 and report["longest"]==2
    assert status_failure_streaks([404,500],server_only=True)["errors"]==1
    assert status_failure_streaks([])["error_rate"] is None

def test_budget_and_invalid():
    with pytest.raises(ValueError):status_failure_streaks([200,500],maximum=1)
    with pytest.raises(ValueError):status_failure_streaks([True])
