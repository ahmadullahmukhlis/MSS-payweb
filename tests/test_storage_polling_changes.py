import asyncio
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_polling_changes import StorageChanges


def test_changes_and_scope(tmp_path):
    disk=Storage(tmp_path)
    disk.put("watched/a",b"old")
    disk.put("watched/b",b"remove")
    watcher=StorageChanges(disk,directory="watched")
    assert watcher.poll()==()
    disk.put("watched/a",b"new contents")
    disk.delete("watched/b")
    disk.put("watched/c",b"create")
    disk.put("other",b"outside")
    changes=watcher.poll()
    assert [(v.name,v.kind) for v in changes]==[
        ("watched/a","modified"),("watched/b","removed"),("watched/c","created")]
    assert changes[0].before.size==3 and changes[0].after.size==12
    assert watcher.poll()==()


def test_budget_failure_preserves_baseline(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"a")
    watcher=StorageChanges(disk,max_entries=1)
    assert watcher.poll()==()
    disk.put("b",b"b")
    with pytest.raises(ValueError,match="budget"):
        watcher.poll()
    disk.delete("b")
    disk.put("a",b"changed")
    assert [v.kind for v in watcher.poll()]==["modified"]


def test_symlink_and_temporary_excluded(tmp_path):
    disk=Storage(tmp_path)
    disk.put("file",b"a")
    (tmp_path/"link").symlink_to(tmp_path/"file")
    (tmp_path/".pyweb-upload-test").write_bytes(b"partial")
    assert list(StorageChanges(disk).snapshot())==["file"]


def test_async_watch(tmp_path):
    async def run():
        disk=Storage(tmp_path)
        watcher=StorageChanges(disk)
        watcher.poll()
        disk.put("new",b"data")
        stream=watcher.watch(interval=.01,max_polls=1)
        batch=await anext(stream)
        assert batch[0].kind=="created"
        await stream.aclose()
        assert watcher.poll()==()
    asyncio.run(run())


def test_disk_integration(tmp_path):
    disk=Storage(tmp_path)
    observer=disk.changes(max_entries=10)
    assert observer.poll()==()
    disk.put("new",b"x")
    assert observer.poll()[0].name=="new"
