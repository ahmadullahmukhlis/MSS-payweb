import secrets
import time
import pytest
from pyweb import Database
from pyweb.auth import User,Token
from pyweb.security import digest
from pyweb.sanctum import ScopedToken,ScopedTokens


@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"tokens.db"))
    for model in (User,Token,ScopedToken):model.__table__.create(db.engine)
    raw=[secrets.token_urlsafe(32) for _ in range(2)]
    with db.transaction() as s:
        users=[User.create(s,email=f"user{i}@example.org",password_hash="unused") for i in range(2)]
        ids=[u.id for u in users]
        s.add_all([Token(digest=digest(r),user_id=i,expires=int(time.time())+3600) for r,i in zip(raw,ids)])
    service=ScopedTokens(db,["read","write"])
    a,b=[service.issue(ids[0],raw[0],["read"])["id"] for _ in range(2)]
    c=service.issue(ids[1],raw[1],["write"])["id"]
    yield service,ids[0],ids[1],a,b,c,raw
    db.engine.dispose()


def test_atomic_revoke(setup):
    s,owner,_,a,b,_,_=setup
    assert s.revoke_many(owner,[a,b],confirmed=True)
    assert s.token_status(owner,[a,b])=={}


def test_foreign_token_rolls_back(setup):
    s,owner,other,a,_,c,_=setup
    assert not s.revoke_many(owner,[a,c],confirmed=True)
    assert a in s.token_status(owner,[a])
    assert c in s.token_status(other,[c])


def test_missing_token_rolls_back(setup):
    s,owner,_,a,_,_,_=setup
    assert not s.revoke_many(owner,[a,"0"*32],confirmed=True)
    assert a in s.token_status(owner,[a])


def test_confirmation_required(setup):
    s,owner,_,a,_,_,_=setup
    with pytest.raises(PermissionError):s.revoke_many(owner,[a],confirmed=1)


def test_invalid_owner(setup):
    s,owner,_,a,_,_,raw=setup
    with pytest.raises(PermissionError):s.issue(True,raw[0],["read"])
    with pytest.raises(ValueError):s.revoke(True,a)


def test_duplicate_ids(setup):
    s,owner,_,a,_,_,_=setup
    with pytest.raises(ValueError):s.revoke_many(owner,[a,a],confirmed=True)


def test_private_inventory(setup):
    s,owner,_,a,_,c,_=setup
    report=s.token_status(owner,[a,c])
    assert list(report)==[a]
    assert set(report[a])=={"id","active","expires","abilities"}
    assert report[a]["active"] and report[a]["abilities"]==["read"]


def test_inventory_order(setup):
    s,owner,_,a,b,_,_=setup
    assert list(s.token_status(owner,[b,a]))==[b,a]


def test_inventory_bounds(setup):
    s,owner,_,a,_,_,_=setup
    with pytest.raises(ValueError):s.token_status(owner,[])
    with pytest.raises(ValueError):s.token_status(owner,[a]*101)


def test_removed_catalog_ability_inactive(setup):
    s,owner,_,a,_,_,_=setup
    narrowed=ScopedTokens(s.db,["write"])
    assert not narrowed.token_status(owner,[a])[a]["active"]
