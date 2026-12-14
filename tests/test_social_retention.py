from pyweb import Database
from pyweb.social import SocialAttempt
from pyweb.social_retention import prune_social_attempts
def test_cleanup_preserves_active_attempts():
    db=Database("sqlite://");SocialAttempt.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for i,expiry in enumerate((10,20,30)):
                s.add(SocialAttempt(state_digest=f"{i:064x}",browser_digest="b"*64,provider="google",verifier="v",nonce="n",expires=expiry))
        assert prune_social_attempts(db,limit=1,now=20)=={"removed":1,"more":True}
        assert prune_social_attempts(db,limit=1,now=20)=={"removed":1,"more":False}
        with db.transaction() as s:assert s.get(SocialAttempt,f"{2:064x}") is not None
    finally:db.engine.dispose()
