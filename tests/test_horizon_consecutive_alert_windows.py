from pyweb.horizon_alerts import AlertPolicy,consecutive_alerts

def test_consecutive_alerts():
    policy=AlertPolicy(minimum_attempts=10)
    bad={"points":[{"done":8,"failed":2,"retried":0}]}
    good={"points":[{"done":10,"failed":0,"retried":0}]}
    insufficient={"points":[{"done":0,"failed":1,"retried":0}]}
    result=consecutive_alerts({"a":bad,"b":bad,"c":insufficient,"d":bad},policy=policy)
    assert result["longest"]["failure-rate"]==2
    assert result["streaks"]["failure-rate"]==1
    assert result["active"]==()
    assert consecutive_alerts({"a":good,"b":bad,"c":bad},policy=policy)["active"]==("failure-rate",)
