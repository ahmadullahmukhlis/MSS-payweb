from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from pyweb import Database
from pyweb.broadcast_shared_presence import Presence,PresenceMember
def test_concurrent_join_cannot_steal_connection(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"presence.db"));PresenceMember.__table__.create(db.engine)
    service=Presence(db,lambda *a:True);barrier=Barrier(2)
    def join(subject):
        barrier.wait(timeout=5)
        try:service.join(subject,"room","shared",subject);return subject
        except PermissionError:return None
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(join,["one","two"]))
        winners=[x for x in results if x is not None]
        assert len(winners)==1
        assert service.members("viewer","room","viewer")==winners
    finally:db.engine.dispose()
