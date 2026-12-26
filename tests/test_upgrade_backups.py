import os
import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,list_backups,prune_backups

def test_retention_only_removes_completed_snapshots(tmp_path):
    paths=[]
    for index in range(5):
        path=create_backup(tmp_path,"frontend")
        complete_backup(path)
        os.utime(path,ns=((1700000000+index*4)*10**9,(1700000000+index*4)*10**9))
        paths.append(path)
    incomplete=create_backup(tmp_path,"frontend")
    backend=create_backup(tmp_path,"backend")
    complete_backup(backend)
    assert paths[0].parent==tmp_path/".mss"/"backups"/"frontend"
    assert len(list_backups(tmp_path))==7
    assert set(prune_backups(tmp_path,kind="frontend"))==set(map(str,paths[:2]))
    assert all(path.exists() for path in paths)
    prune_backups(tmp_path,apply=True,kind="frontend")
    assert not paths[0].exists() and not paths[1].exists()
    assert all(path.exists() for path in [*paths[2:],incomplete,backend])
    with pytest.raises(ValueError):prune_backups(tmp_path,keep=0,apply=True)

def test_symlinked_backup_root_rejected(tmp_path):
    target=tmp_path/"elsewhere"
    target.mkdir()
    try:
        (tmp_path/".mss").symlink_to(target,target_is_directory=True)
    except (OSError,NotImplementedError) as error:
        pytest.skip("Symlink creation unavailable: "+str(error))
    with pytest.raises(ValueError):create_backup(tmp_path,"backend")
    assert not list(target.iterdir())
