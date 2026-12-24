import pytest
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.event_durable_checkpoints import TransactionalCheckpoints,checkpoint_table,CheckpointGap


def setup(**options):
    engine=create_engine("sqlite://")
    metadata=MetaData()
    table=checkpoint_table(metadata)
    effects=Table("effects",metadata,Column("value",Integer,nullable=False))
    metadata.create_all(engine)
    def handle(connection,payload):
        connection.execute(effects.insert().values(value=int(payload)))
    def values():
        with engine.connect() as connection:
            return list(connection.scalars(select(effects.c.value)))
    return TransactionalCheckpoints(engine,table,**options),handle,values


def test_contiguous_batch():
    c,h,values=setup()
    receipts=c.consume_many("a",[(1,b"1"),(2,b"2")],h)
    assert all(r.processed for r in receipts)
    assert c.current("a").offset==2 and values()==[1,2]


def test_replayed_prefix():
    c,h,values=setup()
    c.consume("a",1,b"1",h)
    receipts=c.consume_many("a",[(1,b"1"),(2,b"2")],h)
    assert [r.processed for r in receipts]==[False,True]
    assert values()==[1,2]


def test_all_replayed():
    c,h,values=setup()
    c.consume_many("a",[(1,b"1"),(2,b"2")],h)
    assert not any(r.processed for r in c.consume_many("a",[(1,b"1")],h))
    assert values()==[1,2]


def test_gap_before_first_event():
    c,h,values=setup()
    with pytest.raises(CheckpointGap):
        c.consume_many("a",[(2,b"2")],h)
    assert c.current("a").offset==0 and values()==[]


def test_internal_gap_preflight():
    c,h,values=setup()
    with pytest.raises(CheckpointGap):
        c.consume_many("a",[(1,b"1"),(3,b"3")],h)
    assert values()==[]


def test_handler_failure_rolls_back_batch():
    c,h,values=setup()
    def fail(connection,payload):
        h(connection,payload)
        if payload==b"2":raise RuntimeError("failed")
    with pytest.raises(RuntimeError):
        c.consume_many("a",[(1,b"1"),(2,b"2")],fail)
    assert c.current("a").offset==0 and values()==[]


def test_payload_budget():
    c,h,values=setup(max_payload_bytes=1)
    with pytest.raises(ValueError):
        c.consume_many("a",[(1,b"12")],h)
    with pytest.raises(ValueError):
        c.consume_many("a",[(1,b"1"),(2,b"2")],h,max_total_bytes=1)
    assert values()==[]


def test_bounded_generator():
    c,h,values=setup()
    with pytest.raises(ValueError):
        c.consume_many("a",((i,b"1") for i in range(1,100)),h,maximum=2)
    assert values()==[]


def test_consumer_inventory():
    c,h,values=setup()
    c.consume_many("a",[(1,b"1")],h)
    report=c.current_many(["b","a"])
    assert list(report)==["b","a"]
    assert [r.offset for r in report.values()]==[0,1]


def test_invalid_inventory():
    c,h,values=setup()
    with pytest.raises(ValueError):c.current_many(["a","a"])
    with pytest.raises(ValueError):c.consume_many("a",[(True,b"1")],h)
    assert values()==[]
