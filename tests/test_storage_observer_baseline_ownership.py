import asyncio
from threading import Event, Thread
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_polling_changes import StorageChanges


def test_initial_status(tmp_path):
    w=StorageChanges(Storage(tmp_path))
    assert w.status()=={"primed":False,"entries":0,"revision":0}
    assert w.baseline() is None


def test_readonly_snapshot(tmp_path):
    disk=Storage(tmp_path);disk.put("a",b"a")
    w=StorageChanges(disk);w.poll()
    with pytest.raises(TypeError):w.baseline()["b"]=None
    assert w.status()["entries"]==1


def test_preview_nonmutating(tmp_path):
    disk=Storage(tmp_path);w=StorageChanges(disk);w.poll()
    disk.put("a",b"a")
    assert w.preview()[0].kind=="created"
    assert w.status()["revision"]==1
    assert w.poll()[0].kind=="created"


def test_reset_reprime(tmp_path):
    disk=Storage(tmp_path);w=StorageChanges(disk);w.poll()
    disk.put("a",b"a");w.reset()
    assert not w.status()["primed"]
    assert w.poll()==()
    assert w.status()["revision"]==3


def test_failed_scan_no_revision(tmp_path):
    disk=Storage(tmp_path);w=StorageChanges(disk,max_entries=1)
    disk.put("a",b"a");w.poll();disk.put("b",b"b")
    with pytest.raises(ValueError):w.poll()
    assert w.status()["revision"]==1
    assert list(w.baseline())==["a"]


def test_concurrent_poll_rejected(tmp_path,monkeypatch):
    w=StorageChanges(Storage(tmp_path));started=Event();release=Event()
    original=w.snapshot
    def scan():
        started.set()
        if not release.wait(3):raise RuntimeError("test timed out")
        return original()
    monkeypatch.setattr(w,"snapshot",scan)
    thread=Thread(target=w.poll)
    thread.start()
    try:
        assert started.wait(3)
        with pytest.raises(RuntimeError):w.poll()
    finally:
        release.set();thread.join(3)
    assert not thread.is_alive()
    assert w.status()["revision"]==1


def test_watch_owns_baseline_until_close(tmp_path):
    async def run():
        disk=Storage(tmp_path);w=StorageChanges(disk);w.poll();disk.put("a",b"a")
        stream=w.watch(interval=.01,max_polls=1)
        try:
            assert (await anext(stream))[0].kind=="created"
            with pytest.raises(RuntimeError):w.reset()
            with pytest.raises(RuntimeError):w.preview()
        finally:await stream.aclose()
        assert w.status()["revision"]==2
    asyncio.run(run())


def test_concurrent_watch_rejected(tmp_path):
    async def run():
        disk=Storage(tmp_path);w=StorageChanges(disk);w.poll();disk.put("a",b"a")
        first=w.watch(max_polls=1)
        second=w.watch(max_polls=1)
        try:
            await anext(first)
            with pytest.raises(RuntimeError):await anext(second)
        finally:
            await first.aclose();await second.aclose()
        assert w.poll()==()
    asyncio.run(run())


def test_watch_scan_error_releases_owner(tmp_path):
    async def run():
        disk=Storage(tmp_path);w=StorageChanges(disk,max_entries=1)
        disk.put("a",b"a");w.poll();disk.put("b",b"b")
        with pytest.raises(ValueError):await anext(w.watch(max_polls=1))
        assert w.status()["revision"]==1
    asyncio.run(run())


def test_cancel_does_not_accept_late_snapshot(tmp_path,monkeypatch):
    async def run():
        w=StorageChanges(Storage(tmp_path))
        entered=asyncio.Event();release=asyncio.Event()
        async def scan(*args):
            entered.set();await release.wait()
        monkeypatch.setattr(asyncio,"to_thread",scan)
        stream=w.watch(max_polls=1)
        task=asyncio.create_task(anext(stream))
        await entered.wait();task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert w.status()["revision"]==0
        await stream.aclose()
    asyncio.run(run())
