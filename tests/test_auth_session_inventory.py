from pyweb.database import Database
from pyweb.auth import User,Auth
from pyweb.security import BrowserSession
from pyweb.auth_session_inventory import session_count
def test_empty():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    BrowserSession.__table__.create(db.engine)
    assert session_count(Auth(db),1)==0
