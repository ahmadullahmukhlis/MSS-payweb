import pytest
from pyweb.database import Database
from pyweb.auth import User
from pyweb.social import SocialIdentity
from pyweb.social_explicit_linking import link_verified,unlink

def test_link():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    SocialIdentity.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email="a@example.org",password_hash="unused")
        b=User.create(s,email="b@example.org",password_hash="unused")
        assert link_verified(s,a.id,"google","subject",reauthenticated=True)
        assert not link_verified(s,a.id,"google","subject",reauthenticated=True)
        with pytest.raises(PermissionError):link_verified(s,b.id,"google","subject",reauthenticated=True)
        assert unlink(s,a.id,"google",reauthenticated=True,password_available=True)
