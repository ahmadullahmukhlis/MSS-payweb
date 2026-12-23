import pytest
from sqlalchemy import MetaData, Table, Column, Integer, create_engine, select
from pyweb.event_transactional_inbox import TransactionalInbox, inbox_table, EventIdentityConflict


@pytest.fixture
def setup(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "events.db"))
    metadata = MetaData()
    inbox = inbox_table(metadata)
    effects = Table("effects", metadata, Column("id", Integer, primary_key=True))
    metadata.create_all(engine)
    yield engine, inbox, effects
    engine.dispose()


def test_durable_consumer_isolation_and_replay(setup):
    engine, table, effects = setup
    first = TransactionalInbox(engine, table)
    def handle(connection, payload):
        connection.execute(effects.insert().values(id=int(payload)))
    assert first.consume("orders", "one", b"1", handle).processed
    second = TransactionalInbox(engine, table)
    assert not second.consume("orders", "one", b"1", handle).processed
    assert second.contains("orders", "one")
    assert not second.contains("mail", "one")
    assert second.consume("mail", "one", b"2", handle).processed
    with engine.connect() as conn:
        assert conn.scalars(select(effects.c.id).order_by(effects.c.id)).all() == [1, 2]


def test_rollback_allows_retry(setup):
    engine, table, effects = setup
    inbox = TransactionalInbox(engine, table)
    def broken(connection, payload):
        connection.execute(effects.insert().values(id=1))
        raise RuntimeError("retry")
    with pytest.raises(RuntimeError):
        inbox.consume("orders", "one", b"x", broken)
    assert not inbox.contains("orders", "one")
    with engine.connect() as conn:
        assert conn.scalars(select(effects.c.id)).all() == []
    assert inbox.consume("orders", "one", b"x", lambda c,p: None).processed


def test_payload_conflict(setup):
    engine, table, _ = setup
    inbox = TransactionalInbox(engine, table)
    inbox.consume("orders", "one", b"a", lambda c,p: None)
    with pytest.raises(EventIdentityConflict):
        inbox.consume("orders", "one", b"b", lambda c,p: pytest.fail("handler called"))


def test_invalid_and_async_handler(setup):
    engine, table, _ = setup
    inbox = TransactionalInbox(engine, table, max_payload_bytes=2)
    with pytest.raises(ValueError):
        inbox.consume("orders", "one", b"abc", lambda c,p: None)
    with pytest.raises(ValueError):
        inbox.consume("orders", "bad\nid", b"x", lambda c,p: None)
    async def handler(connection, payload):
        pass
    with pytest.raises(TypeError):
        inbox.consume("orders", "one", b"x", handler)
    assert not inbox.contains("orders", "one")
