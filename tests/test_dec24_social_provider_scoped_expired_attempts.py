import pytest
from sqlalchemy import select
from pyweb.database import Database
from pyweb.social import SocialAttempt
from pyweb.social_retention import scoped_social_retention

@pytest.fixture
def db(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"attempts.db"))
    SocialAttempt.__table__.create(db.engine)
    with db.transaction() as s:
        for key,provider,expiry in [("a","google",1),("b","github",2),("c","google",4),("d","other",0)]:
            s.add(SocialAttempt(state_digest=key,browser_digest="private",provider=provider,
                                verifier="private",nonce="private",expires=expiry))
    yield db
    db.engine.dispose()

def test_preview_and_global_budget(db):
    options=dict(actor=1,authorize=lambda *a:True,now=2,limit=1)
    assert scoped_social_retention(db,["google","github"],**options)=={
        "selected":{"google":1,"github":0},"removed":0,"more":True,"cutoff":2}
    assert scoped_social_retention(db,["google","github"],dry_run=False,**options)["removed"]==1
    assert scoped_social_retention(db,["google","github"],dry_run=False,**options)["removed"]==1
    with db.transaction() as s:
        assert set(s.scalars(select(SocialAttempt.state_digest)))=={"c","d"}

def test_denied_action_preserves_attempts(db):
    with pytest.raises(PermissionError):
        scoped_social_retention(db,["google","github"],actor=1,
            authorize=lambda a,p,action:p=="google",now=2,dry_run=False)
    with db.transaction() as s:assert s.get(SocialAttempt,"a") is not None

def test_preview_does_not_grant_prune(db):
    auth=lambda a,p,action:action=="preview"
    scoped_social_retention(db,["google"],actor=1,authorize=auth,now=2)
    with pytest.raises(PermissionError):
        scoped_social_retention(db,["google"],actor=1,authorize=auth,now=2,dry_run=False)

@pytest.mark.parametrize("providers",[[],["google","google"],[[]],"google"])
def test_invalid_selection(db,providers):
    with pytest.raises(ValueError):
        scoped_social_retention(db,providers,actor=1,authorize=lambda *a:True)
