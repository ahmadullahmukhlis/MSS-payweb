from types import SimpleNamespace
from argon2 import PasswordHasher
from pyweb import Database
from pyweb.auth import User
from pyweb.accounts import AccountState
from pyweb.fortify import Confirm
from pyweb.fortify_recent import RecentConfirmation
def test_session_binding_and_password_change():
    db=Database("sqlite://")
    for model in (User,AccountState):model.__table__.create(db.engine)
    hasher=PasswordHasher(time_cost=1,memory_cost=1024,parallelism=1)
    auth=SimpleNamespace(db=db,hasher=hasher,dummy=hasher.hash("dummy"),limiter=SimpleNamespace(allow=lambda key:True),accounts=SimpleNamespace(check_mfa=lambda *a:True))
    try:
        with db.transaction() as s:s.add(User(id=1,email="a@example.test",password_hash=hasher.hash("long-password")))
        service=RecentConfirmation(auth,b"x"*32)
        grant=service.issue(1,"browser-a",Confirm(password="long-password"))
        assert service.verify(1,"browser-a",grant)
        assert not service.verify(1,"browser-b",grant)
        assert not service.verify(2,"browser-a",grant)
        with db.transaction() as s:s.get(User,1).password_hash=hasher.hash("new-password")
        assert not service.verify(1,"browser-a",grant)
    finally:db.engine.dispose()
