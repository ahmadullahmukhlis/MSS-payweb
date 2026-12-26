from types import SimpleNamespace
from sqlalchemy import create_engine
from pyweb.database_transaction_callback_safety import verify_rollback,transaction_probe_batch
import pytest

def test_probe_callbacks():
    engine=create_engine("sqlite://")
    db=SimpleNamespace(engine=engine)
    try:
        async def wrong(conn):return True
        with pytest.raises(TypeError):verify_rollback(db,wrong)
        assert verify_rollback(db)
        callbacks=[]
        def first(conn):
            callbacks.append(lambda conn:99)
            return 1
        callbacks.extend([first,lambda conn:2])
        assert transaction_probe_batch(db,callbacks)==(1,2)
    finally:engine.dispose()
