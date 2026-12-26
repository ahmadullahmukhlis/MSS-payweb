import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,verify_backup,restore_backup

def test_integrity_and_restore(tmp_path):
    live=tmp_path/"main.py"
    live.write_text("value=2\n")
    backup=create_backup(tmp_path,"backend")
    saved=backup/"main.py"
    saved.write_text("value=1\n")
    complete_backup(backup)
    assert verify_backup(tmp_path,"backend",backup.name)=={"status":"verified","files":1}
    saved.write_text("value=3\n")
    with pytest.raises(ValueError,match="integrity mismatch"):
        restore_backup(tmp_path,"backend",backup.name,apply=True)
    assert live.read_text()=="value=2\n"

@pytest.mark.parametrize("change",["add","remove"])
def test_inventory_changes(tmp_path,change):
    backup=create_backup(tmp_path,"backend")
    saved=backup/"main.py"
    saved.write_text("value=1\n")
    complete_backup(backup)
    if change=="remove":saved.unlink()
    else:(backup/"unexpected").write_text("extra")
    with pytest.raises(ValueError,match="integrity mismatch"):
        verify_backup(tmp_path,"backend",backup.name)

def test_old_snapshot_unverified(tmp_path):
    backup=create_backup(tmp_path,"backend")
    (backup/"main.py").write_text("value=1\n")
    (backup/".mss-complete").write_text("1\n")
    assert verify_backup(tmp_path,"backend",backup.name)["status"]=="unverified"
    with pytest.raises(ValueError,match="no integrity manifest"):
        restore_backup(tmp_path,"backend",backup.name)


@pytest.mark.parametrize("marker",[b"",b"1",b"invalid",b"1\nextra"])
def test_invalid_completion_marker(tmp_path,marker):
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-complete").write_bytes(marker)
    with pytest.raises(ValueError,match="completion marker"):
        verify_backup(tmp_path,"backend",backup.name)

def test_legacy_windows_marker(tmp_path):
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-complete").write_bytes(b"1\r\n")
    assert verify_backup(tmp_path,"backend",backup.name)["status"]=="verified"

@pytest.mark.parametrize("manifest",[
    '{"version":1,"version":1,"files":{}}',
    '{"version":true,"files":{}}',
    '{"version":1,"files":{"a":{"sha256":"bad","size":1}}}',
])
def test_invalid_manifest_schema(tmp_path,manifest):
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-manifest.json").write_text(manifest)
    with pytest.raises(ValueError,match="manifest"):
        verify_backup(tmp_path,"backend",backup.name)
