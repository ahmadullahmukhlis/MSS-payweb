import pytest
from pyweb.horizon_controls import controls_router,worker_transition_plan
def test_auth():
    with pytest.raises(TypeError):controls_router(None,None,lambda *a:True)
def test_plan_budget():
    with pytest.raises(ValueError):worker_transition_plan({str(i):[True,False] for i in range(101)})
