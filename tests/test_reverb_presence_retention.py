import pytest
from pyweb import Database
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_presence_retention import prune_presence

def test_bounded_cleanup_preserves_live_connections_and_other_keys():
    db=Database("sqlite://")
    PresenceMember.__table__.create(db.engine)
    service=Presence(db,lambda *a:True,clock=lambda:100)
    try:
        with db.transaction() as s:
            for channel,connection,expires in [("a","one",99),("a","two",100),("b","one",101),("b","two",50)]:
                s.add(PresenceMember(channel=channel,connection=connection,subject="user",expires=expires))
        assert prune_presence(service,limit=2)=={"removed":2,"more":True}
        assert prune_presence(service,limit=2)=={"removed":1,"more":False}
        assert prune_presence(service)=={"removed":0,"more":False}
        assert service.members(1,"b","user")==["user"]
        with pytest.raises(ValueError):prune_presence(service,limit=True)
    finally:db.engine.dispose()
