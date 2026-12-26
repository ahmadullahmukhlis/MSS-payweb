from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.database_read_replica import ReplicaRouter
import pytest

def test_primary_pin_precedes_write_callback():
    @contextmanager
    def transaction():yield object()
    primary=SimpleNamespace(engine=SimpleNamespace(dialect=SimpleNamespace(name="postgresql")),transaction=transaction)
    replica=SimpleNamespace(engine=primary.engine)
    router=ReplicaRouter(primary,{"reader":replica})
    with router.scope():
        assert router.choose()[0]=="reader"
        def write(session):
            assert router.choose()[0]=="primary"
            return 1
        assert router.write(write)==1
        assert router.choose()[0]=="primary"
    with router.scope():
        assert router.choose()[0]=="reader"
        def fail(session):raise RuntimeError("write failed")
        with pytest.raises(RuntimeError):router.write(fail)
        assert router.choose()[0]=="primary"
