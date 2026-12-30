from contextlib import contextmanager
from types import SimpleNamespace
import time
import pytest
from pyweb.auth_guards import TokenGuard,SessionGuard,Principal


class DB:
    @contextmanager
    def transaction(self):
        yield SimpleNamespace(get=lambda *args:SimpleNamespace(user_id=1,expires=time.time()+60))


class Provider:
    def __bool__(self):return False
    def retrieve(self,session,identity):return Principal(identity,{"role":"test"})


def test_explicit_provider_is_not_replaced_by_truthiness():
    db=DB()
    sessions=SimpleNamespace(db=db,cookie="session",current=lambda request:1)
    request=SimpleNamespace(headers=SimpleNamespace(getlist=lambda name:["Bearer "+"x"*43]),cookies={"session":"token"})
    for guard,source in ((TokenGuard,db),(SessionGuard,sessions)):
        with pytest.raises(TypeError,match="Invalid user provider"):
            guard(source,provider=False)
        assert guard(source,provider=Provider()).resolve(request).attributes["role"]=="test"
        invalid=SimpleNamespace(retrieve=lambda *args:True)
        with pytest.raises(TypeError,match="Invalid provider principal"):
            guard(source,provider=invalid).resolve(request)
