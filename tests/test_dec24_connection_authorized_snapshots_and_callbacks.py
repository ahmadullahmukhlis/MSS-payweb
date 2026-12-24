import pytest
from sqlalchemy import text
from pyweb.database_multi_connection_registry import Connections,connection_authorized_transactions

@pytest.fixture
def registry():
    c=Connections({"default":"sqlite://","other":"sqlite://"})
    try:yield c
    finally:c.close()

def test_coroutine_result_rejected_and_rollback(registry):
    with registry.transaction() as s:s.execute(text("CREATE TABLE sample (id INTEGER)"))
    async def deferred():return 1
    def callback(s):
        s.execute(text("INSERT INTO sample VALUES (1)"))
        return deferred()
    with pytest.raises(TypeError):registry.run_transaction(callback)
    assert registry.run_transaction(lambda s:s.execute(text("SELECT COUNT(*) FROM sample")).scalar_one())==0

def test_authorization_precedes_transactions(registry):
    def forbidden(s):pytest.fail("transaction callback executed")
    with pytest.raises(PermissionError):
        connection_authorized_transactions(registry,{"default":forbidden,"other":forbidden},
            actor=1,authorize=lambda a,n:n=="default")

def test_callback_inventory_frozen(registry):
    callbacks={"default":lambda s:1,"other":lambda s:2}
    def permit(a,n):
        callbacks["other"]=lambda s:99
        return True
    assert connection_authorized_transactions(registry,callbacks,actor=1,authorize=permit)=={"default":1,"other":2}

def test_probe_rejects_generator_and_async_policy(registry):
    with pytest.raises(ValueError):registry.probe_connections(lambda d:True,names=iter(["default"]))
    async def probe(d):return True
    with pytest.raises(TypeError):registry.probe_connections(probe)
    with pytest.raises(ValueError):registry.probe_connections(lambda d:True,names=["default","default"])
