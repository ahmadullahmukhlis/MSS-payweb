import asyncio
import pytest
from datetime import datetime, timedelta, timezone, date
from pyweb.time_travel import Clock

BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def clock():
    return Clock(lambda: BASE)


def test_now():
    assert clock().now() == BASE
    assert clock().now("Asia/Kabul").hour == 4


def test_timestamp():
    assert clock().timestamp() == BASE.timestamp()


def test_today():
    assert clock().today() == date(2026, 1, 1)


def test_frozen():
    assert not clock().frozen()


def test_freeze():
    c = clock()
    c.freeze(BASE + timedelta(days=1))
    assert c.frozen() and c.today() == date(2026, 1, 2)


def test_reset():
    c = clock()
    token = c.freeze(BASE + timedelta(days=1))
    c.reset(token)
    assert c.now() == BASE and not c.frozen()


def test_at():
    c = clock()
    with pytest.raises(RuntimeError):
        with c.at(BASE + timedelta(days=2)):
            raise RuntimeError("restore")
    assert c.now() == BASE


def test_travel():
    c = clock()
    with c.travel(timedelta(hours=1)):
        assert c.now() == BASE + timedelta(hours=1)
    assert c.now() == BASE


def test_advance():
    c = clock()
    with pytest.raises(RuntimeError):
        c.advance(timedelta(seconds=1))
    with c.at(BASE):
        assert c.advance(timedelta(seconds=1)) == BASE + timedelta(seconds=1)


def test_real_time():
    c = clock()
    with c.at(BASE + timedelta(days=1)):
        with c.real_time():
            assert c.now() == BASE
        assert c.today() == date(2026, 1, 2)


def test_task_isolation():
    c = clock()
    async def worker(days):
        with c.travel(timedelta(days=days)):
            await asyncio.sleep(0)
            return c.today()
    async def run():
        return await asyncio.gather(worker(1), worker(2))
    assert asyncio.run(run()) == [date(2026, 1, 2), date(2026, 1, 3)]
    assert c.now() == BASE
