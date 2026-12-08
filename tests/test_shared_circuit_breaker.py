from pyweb.database import Database
from pyweb.shared_circuit_breaker import CircuitState,CircuitBreaker

def test_shared():
    db=Database("sqlite://")
    CircuitState.__table__.create(db.engine)
    now=[100]
    a=CircuitBreaker(db,"api",threshold=2,cooldown=10,clock=lambda:now[0])
    b=CircuitBreaker(db,"api",threshold=2,cooldown=10,clock=lambda:now[0])
    a.failure()
    assert b.permits()
    b.failure()
    assert not a.permits()
    now[0]=110
    assert a.permits()
    a.reset()
    assert b.permits()
