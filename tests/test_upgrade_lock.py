import os
import subprocess
import sys
import pytest
from pyweb.upgrade_lock import upgrade_lock,serialize_apply

def test_nested_lock_and_release(tmp_path):
    with upgrade_lock(tmp_path):
        with upgrade_lock(tmp_path):
            assert (tmp_path/".mss"/"upgrade.lock").is_file()
    with upgrade_lock(tmp_path):pass

def test_release_after_exception(tmp_path):
    with pytest.raises(RuntimeError):
        with upgrade_lock(tmp_path):raise RuntimeError("failed")
    with upgrade_lock(tmp_path):pass

def test_preview_remains_read_only(tmp_path):
    @serialize_apply
    def operation(root,*,apply=False):return apply
    assert operation(tmp_path) is False
    assert not (tmp_path/".mss").exists()
    assert operation(tmp_path,apply=True) is True

def test_second_process_cannot_acquire(tmp_path):
    script="from pyweb.upgrade_lock import upgrade_lock\nimport sys\nwith upgrade_lock(sys.argv[1]): pass"
    with upgrade_lock(tmp_path):
        result=subprocess.run([sys.executable,"-c",script,str(tmp_path)],capture_output=True,text=True,timeout=15)
        assert result.returncode!=0
        assert "Another upgrade or backup operation" in result.stderr
    result=subprocess.run([sys.executable,"-c",script,str(tmp_path)],capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stderr


def test_upgrade_lock_ignore_is_idempotent(tmp_path):
    with upgrade_lock(tmp_path):pass
    ignore=tmp_path/".mss"/".gitignore"
    assert ignore.read_bytes()==b"/upgrade.lock\n"
    with upgrade_lock(tmp_path):pass
    assert ignore.read_bytes()==b"/upgrade.lock\n"

def test_upgrade_lock_preserves_existing_ignore(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    ignore=directory/".gitignore"
    original=b"# custom\n*.cache\n!/upgrade.lock"
    ignore.write_bytes(original)
    with upgrade_lock(tmp_path):pass
    assert ignore.read_bytes()==original+b"\n/upgrade.lock\n"

def test_upgrade_lock_refuses_symlink_ignore(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    target=tmp_path/"custom-ignore"
    target.write_bytes(b"custom")
    ignore=directory/".gitignore"
    try:ignore.symlink_to(target)
    except (OSError,NotImplementedError):pytest.skip("Symlink creation unavailable")
    with pytest.raises(ValueError,match="symlinked upgrade ignore"):
        with upgrade_lock(tmp_path):pass
    assert target.read_bytes()==b"custom"
    ignore.unlink()
    with upgrade_lock(tmp_path):pass


def test_child_task_cannot_inherit_reentrancy(tmp_path):
    import asyncio
    async def child():
        with pytest.raises(ValueError,match="Another upgrade"):
            with upgrade_lock(tmp_path):pass
    async def parent():
        with upgrade_lock(tmp_path):
            with upgrade_lock(tmp_path):pass
            await asyncio.create_task(child())
    asyncio.run(parent())

def test_copied_context_in_thread_cannot_inherit_reentrancy(tmp_path):
    from contextvars import copy_context
    from concurrent.futures import ThreadPoolExecutor
    def attempt():
        with pytest.raises(ValueError,match="Another upgrade"):
            with upgrade_lock(tmp_path):pass
    with upgrade_lock(tmp_path):
        context=copy_context()
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(context.run,attempt).result(timeout=10)

def test_stale_context_cannot_bypass_new_lock(tmp_path):
    from contextvars import copy_context
    with upgrade_lock(tmp_path):
        context=copy_context()
    script="from pyweb.upgrade_lock import upgrade_lock; import sys;\nwith upgrade_lock(sys.argv[1]): pass"
    def attempt():
        with upgrade_lock(tmp_path):
            result=subprocess.run([sys.executable,"-c",script,str(tmp_path)],capture_output=True,text=True,timeout=15)
            assert result.returncode!=0
            assert "Another upgrade or backup operation" in result.stderr
    context.run(attempt)


def test_lock_rejects_directory(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    (directory/"upgrade.lock").mkdir()
    with pytest.raises(ValueError,match="file type"):
        with upgrade_lock(tmp_path):pass

def test_lock_rejects_hardlink(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    target=tmp_path/"original"
    target.write_bytes(b"untouched")
    try:os.link(target,directory/"upgrade.lock")
    except (OSError,NotImplementedError):pytest.skip("Hard links unavailable")
    with pytest.raises(ValueError,match="hard-linked"):
        with upgrade_lock(tmp_path):pass
    assert target.read_bytes()==b"untouched"

@pytest.mark.skipif(not hasattr(os,"mkfifo"),reason="FIFO unavailable")
def test_lock_rejects_fifo(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    os.mkfifo(directory/"upgrade.lock")
    with pytest.raises(ValueError,match="file type"):
        with upgrade_lock(tmp_path):pass

@pytest.mark.skipif(os.name=="nt",reason="Windows may prevent renaming open files")
def test_replaced_lock_identity_rejected(tmp_path,monkeypatch):
    from pyweb import upgrade_lock as lock_module
    original=lock_module._ignore_lock
    def replace(directory):
        path=directory/"upgrade.lock"
        path.rename(directory/"old.lock")
        path.write_bytes(b"replacement")
        original(directory)
    monkeypatch.setattr(lock_module,"_ignore_lock",replace)
    with pytest.raises(ValueError,match="identity changed"):
        with upgrade_lock(tmp_path):pytest.fail("Must not enter operation")


def test_ignore_rejects_hardlink(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    target=tmp_path/"original"
    target.write_bytes(b"untouched")
    try:os.link(target,directory/".gitignore")
    except (OSError,NotImplementedError):pytest.skip("Hard links unavailable")
    with pytest.raises(ValueError,match="hard-linked"):
        with upgrade_lock(tmp_path):pass
    assert target.read_bytes()==b"untouched"

def test_ignore_rejects_oversized_file(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    ignore=directory/".gitignore"
    content=b"x"*(1024*1024+1)
    ignore.write_bytes(content)
    with pytest.raises(ValueError,match="size limit"):
        with upgrade_lock(tmp_path):pass
    assert ignore.read_bytes()==content
    ignore.write_bytes(b"# custom")
    with upgrade_lock(tmp_path):pass
    assert ignore.read_bytes()==b"# custom\n/upgrade.lock\n"

def test_ignore_rejects_append_beyond_limit(tmp_path):
    directory=tmp_path/".mss"
    directory.mkdir()
    ignore=directory/".gitignore"
    content=b"x"*(1024*1024)
    ignore.write_bytes(content)
    with pytest.raises(ValueError,match="size limit"):
        with upgrade_lock(tmp_path):pass
    assert ignore.read_bytes()==content


@pytest.mark.parametrize("name",["upgrade.lock",".gitignore"])
def test_redirected_metadata_file_rejected(tmp_path,monkeypatch,name):
    from pathlib import Path
    from types import SimpleNamespace
    import stat
    directory=tmp_path/".mss"
    directory.mkdir()
    target=directory/name
    target.write_bytes(b"original")
    original=Path.lstat
    def inspect(path,*args,**kwargs):
        if path==target:
            return SimpleNamespace(st_mode=stat.S_IFREG,st_file_attributes=0x400)
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"lstat",inspect)
    with pytest.raises(ValueError,match="redirected upgrade metadata"):
        with upgrade_lock(tmp_path):pytest.fail("Must not enter operation")
    assert target.read_bytes()==b"original"

def test_redirected_metadata_directory_rejected(tmp_path,monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace
    import stat
    directory=tmp_path/".mss"
    directory.mkdir()
    original=Path.lstat
    def inspect(path,*args,**kwargs):
        if path==directory:
            return SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=0x400)
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"lstat",inspect)
    with pytest.raises(ValueError,match="redirected upgrade metadata"):
        with upgrade_lock(tmp_path):pytest.fail("Must not enter operation")
    assert not (directory/"upgrade.lock").exists()
