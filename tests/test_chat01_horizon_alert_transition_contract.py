import pytest
from pyweb.horizon_delivery import alert_code_selection,validate_alert_states,alert_observation_summary,publish

def test_invalid_job():
    with pytest.raises(ValueError):publish(None,[])

def test_code_selection():
    with pytest.raises(ValueError):alert_code_selection(["failure-rate"]*4)

def test_timestamp():
    with pytest.raises(ValueError):validate_alert_states([{"code":"failure-rate","active":True,"observed_at":2**63}])

def test_age():
    rows=[{"code":"failure-rate","active":True,"observed_at":10}]
    assert alert_observation_summary(rows,now=20)=={"ages":{"failure-rate":10},"oldest_age":10,"newest_age":10,"active_count":1}
    with pytest.raises(ValueError):alert_observation_summary(rows,now=9)
