import pytest
from pyweb import Database
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_member_pages import member_page

def test_live_distinct_members_and_policy():
    db=Database("sqlite://")
    PresenceMember.__table__.create(db.engine)
    service=Presence(db,lambda user,ch,sub:user==1,clock=lambda:100)
    try:
        with db.transaction() as s:
            for ch,conn,sub,expires in [("room","1","a",120),("room","2","a",120),("room","3","b",120),("room","4","c",100),("other","1","z",120)]:
                s.add(PresenceMember(channel=ch,connection=conn,subject=sub,expires=expires))
        assert member_page(service,1,"room","a",limit=1)=={"members":["a"],"next_after":"a"}
        assert member_page(service,1,"room","a",after="a")=={"members":["b"],"next_after":None}
        with pytest.raises(PermissionError):member_page(service,2,"room","a")
    finally:db.engine.dispose()
