from pyweb.database import Database
from pyweb.broadcast_shared_presence import PresenceMember,Presence

def test_presence():
    db=Database("sqlite://")
    PresenceMember.__table__.create(db.engine)
    now=[10]
    p=Presence(db,lambda user,channel,subject:user==subject,clock=lambda:now[0])
    p.join("a","orders","c1","a",ttl=5)
    p.join("a","orders","c2","a",ttl=5)
    assert p.members("a","orders","a")==["a"]
    assert p.leave("orders","c1","a")
    now[0]=15
    assert p.members("a","orders","a")==[]
    assert p.prune()==1
