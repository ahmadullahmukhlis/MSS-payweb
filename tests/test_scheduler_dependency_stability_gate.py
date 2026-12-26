import pytest
from pyweb.scheduler_dependency_readiness import dependency_stability_report

def test_stability():
    history=[{"db":True,"cache":False},{"db":True,"cache":True},{"db":True,"cache":True}]
    report=dependency_stability_report(history)
    assert report["streaks"]=={"db":3,"cache":2}
    assert report["blocked"]==("cache",) and not report["ready"]
    assert dependency_stability_report(history,required=["db"])["ready"]
    assert dependency_stability_report(history,consecutive=2)["ready"]
    assert not dependency_stability_report([])["ready"]
    with pytest.raises(ValueError):dependency_stability_report([{"a":True},{"b":True}])
