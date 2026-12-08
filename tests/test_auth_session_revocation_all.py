from pyweb.database import Database
from pyweb.auth import User,Token
from pyweb.security import BrowserSession
from pyweb.auth_session_revocation_all import revoke_all

def test_revoke():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    Token.__table__.create(db.engine)
    BrowserSession.__table__.create(db.engine)
    with db.transaction() as s:
        u=User.create(s,email="a@example.org",password_hash="unused")
        v=User.create(s,email="b@example.org",password_hash="unused")
        s.add_all([Token(digest="a"*64,user_id=u.id,expires=999),Token(digest="b"*64,user_id=v.id,expires=999)])
        s.flush()
        assert revoke_all(s,u.id)=={"tokens":1,"sessions":0}
        assert s.get(Token,"b"*64) is not None
