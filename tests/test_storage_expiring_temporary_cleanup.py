import os
from pyweb.filesystem import Storage
from pyweb.storage_expiring_temporary_cleanup import cleanup_uploads

def test_cleanup(tmp_path):
    disk=Storage(tmp_path)
    p=tmp_path/".pyweb-upload-old"
    p.write_bytes(b"data")
    os.utime(p,(1,1))
    disk.put("normal",b"keep")
    opts=dict(older_than=10,clock=lambda:100)
    assert cleanup_uploads(disk,**opts)["deleted"]==0
    assert p.exists()
    assert cleanup_uploads(disk,**opts,confirmed=True)["deleted"]==1
    assert disk.exists("normal")
