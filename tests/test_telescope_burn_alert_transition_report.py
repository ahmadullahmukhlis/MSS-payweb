import pytest
from pyweb.telescope_burn_monitor import burn_report_transitions

def report(end,a,b,c):
    return {"end":end,"target_basis_points":9900,"routes":{"/a":{"fast":{"state":a}},"/b":{"fast":{"state":b}},"/c":{"fast":{"state":c}}}}

def test_transitions():
    before=report(1,"normal","breached","breached")
    after=report(2,"breached","normal","insufficient-data")
    result=burn_report_transitions(before,after)
    assert result=={"new":(("/a","fast"),),"resolved":(("/b","fast"),),"continuing":(),"insufficient":(("/c","fast"),)}
    with pytest.raises(ValueError):burn_report_transitions(after,before)
