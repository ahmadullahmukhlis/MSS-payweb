from argon2 import PasswordHasher
from pyweb.database import Database
from pyweb.auth import User
from pyweb.auth_password_rehash_workflow import upgrade_hash

def test_upgrade():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    old=PasswordHasher(time_cost=1,memory_cost=1024,parallelism=1)
    new=PasswordHasher(time_cost=2,memory_cost=1024,parallelism=1)
    with db.transaction() as s:
        row=User.create(s,email="test@example.org",password_hash=old.hash("password"))
        assert not upgrade_hash(s,row.id,"wrong",new)
        assert upgrade_hash(s,row.id,"password",new)
        s.refresh(row)
        assert not new.check_needs_rehash(row.password_hash)
