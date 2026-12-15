import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job

def test_dispatch_validation_precedes_persistence():
    db=Database("sqlite://");Job.__table__.create(db.engine)
    queue=Queue(db);queue.register("work",lambda payload:None)
    try:
        for payload,delay in [({"value":float("nan")},0),("x"*1048576,0),({},-1),({},True),({},1.5),({},365*86400+1)]:
            with pytest.raises(ValueError):queue.dispatch("work",payload,delay)
        with db.transaction() as s:assert s.query(Job).count()==0
        identity=queue.dispatch("work",{"value":1},delay=1)
        with db.transaction() as s:assert s.get(Job,identity).payload=='{"value": 1}'
    finally:db.engine.dispose()
