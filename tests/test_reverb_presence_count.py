import pytest
from pyweb import Database
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_presence_count import presence_count
def test_live_counts_exclude_expired_and_other_channels():
    db=Database("sqlite://");PresenceMember.__table__.create(db.engine)
    service=Presence(db,lambda u,c,s:u==1,clock=lambda:100)
    try:
        for channel,conn,subject,ttl in [("room","a","x",10),("room","b","x",10),("room","c","y",10),("other","a","z",10)]:
            service.join(1,channel,conn,subject,ttl=ttl)
        with db.transaction() as s:s.add(PresenceMember(channel="room",connection="old",subject="old",expires=100))
        assert presence_count(service,1,"room","x")=={"members":2,"connections":3}
        with pytest.raises(PermissionError):presence_count(service,2,"room","x")
    finally:db.engine.dispose()
