from pyweb.database import Database
from pyweb.database_connection_health import readiness

def test_readiness():
    db=Database("sqlite://")
    ticks=iter([0,0.125])
    assert readiness(db,clock=lambda:next(ticks))=={"ready":True,"elapsed_ms":125}
