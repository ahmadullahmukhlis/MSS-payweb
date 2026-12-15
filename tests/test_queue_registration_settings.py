import pytest
from pyweb.queue import Queue
@pytest.mark.parametrize("settings",[{"max_attempts":True},{"max_attempts":1.5},{"lease_seconds":True},{"lease_seconds":0},{"lease_seconds":2.5}])
def test_invalid_worker_settings(settings):
    with pytest.raises(ValueError):Queue(None,**settings)
def test_registration_checks_before_mutating_registry():
    q=Queue(None)
    for name,handler,context in [("",lambda p:None,False),("x"*201,lambda p:None,False),("job",None,False),("job",lambda p:None,1)]:
        with pytest.raises(ValueError):q.register(name,handler,with_context=context)
    assert not q.handlers and not q.context_handlers
    q.register("job",lambda p:None,with_context=True)
    assert "job" in q.context_handlers
    q.register("job",lambda p:None)
    assert "job" not in q.context_handlers
