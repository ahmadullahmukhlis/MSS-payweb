import pytest
from pyweb import backend_update

@pytest.mark.parametrize("external_edit",[False,True])
def test_backend_rollback_preserves_external_edits(tmp_path,monkeypatch,external_edit):
    main=tmp_path/"main.py"
    original=(backend_update.ANCHOR+"\n").encode()
    main.write_bytes(original)
    migration=tmp_path/"new_migration.py"
    monkeypatch.setattr(backend_update,"_team_migration_plan",lambda root:(migration,b"value=1\n"))
    def fail(snapshot):
        if external_edit:
            main.write_bytes(b"custom=True\n")
            migration.write_bytes(b"value=2\n")
        raise OSError("injected failure")
    monkeypatch.setattr(backend_update,"complete_backup",fail)
    with pytest.raises(ValueError if external_edit else OSError):
        backend_update.update_backend(tmp_path,apply=True)
    assert main.read_bytes()==(b"custom=True\n" if external_edit else original)
    if external_edit:
        assert migration.read_bytes()==b"value=2\n"
    else:
        assert not migration.exists()
