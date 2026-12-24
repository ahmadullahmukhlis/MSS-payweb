import os
import time
from types import SimpleNamespace
from threading import Lock
import pytest
from pyweb.storage_expiring_temporary_cleanup import cleanup_uploads,execute_preview,authorized_preview

def test_scan_budget_does_not_delete_partial_selection(tmp_path):
    old=tmp_path/".pyweb-upload-a"
    old.write_bytes(b"old")
    os.utime(old,(1,1))
    (tmp_path/"ordinary").write_bytes(b"x")
    with pytest.raises(ValueError,match="scan budget"):
        cleanup_uploads(SimpleNamespace(root=tmp_path),older_than=1,limit=10,confirmed=True,scan_limit=1)
    assert old.exists()

def test_root_symlink_rejected(tmp_path):
    root=tmp_path/"real"
    root.mkdir()
    link=tmp_path/"alias"
    link.symlink_to(root,target_is_directory=True)
    with pytest.raises(ValueError,match="root"):
        cleanup_uploads(SimpleNamespace(root=link),older_than=1)

@pytest.mark.parametrize("row",[None,{},{"name":[]},{"name":"../.pyweb-upload-x","bytes":1,"mtime_ns":1,"inode":1,"device":1}])
def test_malformed_preview_rejected(tmp_path,row):
    with pytest.raises(ValueError):
        execute_preview(SimpleNamespace(root=tmp_path),{"cutoff":time.time()-1,"items":[row]},
                        actor="u",authorize=lambda *a:True,confirmed=True,lock=Lock())

def test_async_authorizer_rejected(tmp_path):
    async def authorize(*args):
        return True
    with pytest.raises(TypeError):
        authorized_preview(SimpleNamespace(root=tmp_path),actor="u",authorize=authorize,older_than=1)

def test_scan_limit_validation(tmp_path):
    with pytest.raises(ValueError):
        cleanup_uploads(SimpleNamespace(root=tmp_path),older_than=1,scan_limit=True)
