import pytest
from pyweb.vapor import LambdaConfig
from pyweb.vapor_schedule import manifest,handler
def test_disabled_schedule_and_event_validation():
    p=manifest(LambdaConfig("Scheduler"),minutes=1)["Resources"]["Scheduler"]["Properties"]
    assert p["Handler"]=="lambda_schedule.handler"
    assert p["ReservedConcurrentExecutions"]==1
    assert p["Events"]["Tick"]["Properties"]["Schedule"]=="rate(1 minute)"
    assert p["Events"]["Tick"]["Properties"]["Enabled"] is False
    calls=[];run=handler(lambda:(calls.append(1) or True))
    with pytest.raises(ValueError):run({"task":"untrusted"},None)
    assert not calls
    assert run({"task":"scheduled"},None)=={"completed":True}
    with pytest.raises(RuntimeError):handler(lambda:False)({"task":"scheduled"},None)
