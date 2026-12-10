import pytest
from pyweb.reactive_action_observation_adapter import observed_action
def test_observation():
    records=[]
    def fail(u,d):raise ValueError("synthetic")
    with pytest.raises(ValueError):observed_action(fail,records.append,component="Demo",action="save",clock=lambda:1)(1,{})
    assert records==[{"component":"Demo","action":"save","status":"failed","seconds":0}]
