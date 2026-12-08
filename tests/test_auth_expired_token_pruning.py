from pyweb.database import Database
from pyweb.auth import User,Token
from pyweb.auth_expired_token_pruning import prune_tokens

def test_prune():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    Token.__table__.create(db.engine)
    with db.transaction() as s:
        user=User.create(s,email="u@example.org",password_hash="unused")
        s.add_all([Token(digest="a"*64,user_id=user.id,expires=10),Token(digest="b"*64,user_id=user.id,expires=20)])
    assert prune_tokens(db,clock=lambda:10)==1
    with db.transaction() as s:assert s.get(Token,"b"*64) is not None
