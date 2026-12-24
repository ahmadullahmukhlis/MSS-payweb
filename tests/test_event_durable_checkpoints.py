from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
import pytest
from pyweb.event_durable_checkpoints import TransactionalCheckpoints,checkpoint_table,CheckpointGap


def setup():
    engine=create_engine("sqlite://")
    metadata=MetaData()
    table=checkpoint_table(metadata)
    effects=Table("effects",metadata,Column("value",Integer,nullable=False))
    metadata.create_all(engine)
    def handler(connection,payload):
        connection.execute(effects.insert().values(value=int(payload)))
    return engine,table,effects,handler


def test_order_replay_and_consumer_isolation():
    engine,table,effects,handler=setup()
    c=TransactionalCheckpoints(engine,table)
    assert c.current("a").offset==0
    assert c.consume("a",1,b"1",handler).processed
    assert not c.consume("a",1,b"1",handler).processed
    with pytest.raises(CheckpointGap):c.consume("a",3,b"3",handler)
    assert TransactionalCheckpoints(engine,table).current("a").offset==1
    assert c.consume("a",2,b"2",handler).processed
    assert c.consume("b",1,b"4",handler).processed
    assert c.current("b").offset==1
    with engine.connect() as connection:
        assert sorted(connection.scalars(select(effects.c.value)))==[1,2,4]


def test_failure_rolls_back_effects_and_checkpoint():
    engine,table,effects,handler=setup()
    c=TransactionalCheckpoints(engine,table)
    def fail(connection,payload):
        handler(connection,payload)
        raise RuntimeError("failed")
    with pytest.raises(RuntimeError):c.consume("a",1,b"1",fail)
    assert c.current("a").offset==0
    with engine.connect() as connection:
        assert list(connection.scalars(select(effects.c.value)))==[]
    assert c.consume("a",1,b"1",handler).processed


def test_validation_and_sync_contract():
    engine,table,effects,handler=setup()
    c=TransactionalCheckpoints(engine,table,max_payload_bytes=2)
    for offset in (True,0,2**63):
        with pytest.raises(ValueError):c.consume("a",offset,b"1",handler)
    with pytest.raises(ValueError):c.consume("a",1,b"123",handler)
    async def async_handler(connection,payload):pass
    with pytest.raises(TypeError):c.consume("a",1,b"1",async_handler)
    assert c.current("a").offset==0
