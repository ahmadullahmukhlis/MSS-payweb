import pytest
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal


def test_unfinished_custom_guard_does_not_fall_back():
    calls=[]
    async def unfinished():return None
    result=unfinished()
    class Guard:
        def resolve(self,request):return result
    manager=AuthManager().register("api",Guard()).register("other",CallbackGuard(lambda request:calls.append(request) or Principal(1,{})))
    with pytest.raises(TypeError):
        manager.resolve(object(),"api","other")
    assert result.cr_frame is None
    assert calls==[]
