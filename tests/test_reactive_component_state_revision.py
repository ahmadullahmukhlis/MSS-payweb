import pytest
from types import SimpleNamespace
from fastapi import HTTPException
from pyweb.reactive_component_state_revision import revisioned_action
def test_revision():
    state={"revision":0}
    def apply(u,d,old,new):
        if state["revision"]!=old:return False
        state["revision"]=new
        return True
    handler=revisioned_action(lambda u,d:state["revision"],apply)
    handler(1,SimpleNamespace(revision=0))
    with pytest.raises(HTTPException) as exc:handler(1,SimpleNamespace(revision=0))
    assert exc.value.status_code==409 and state["revision"]==1
