import json
import pytest
from pyweb.upgrade_backups import migrate_legacy_backups,configure_editor_exclusions,list_backups,prune_backups

def test_legacy_migration_preserves_data(tmp_path):
    old=tmp_path/"frontend-backup-20261224-100232"
    old.mkdir()
    (old/"asset.js").write_text("original")
    plan=migrate_legacy_backups(tmp_path)
    assert len(plan)==1 and old.exists()
    assert not (tmp_path/".mss").exists()
    migrate_legacy_backups(tmp_path,apply=True)
    assert not old.exists()
    rows=list_backups(tmp_path)
    assert len(rows)==1 and rows[0]["completed"] is False
    from pathlib import Path
    assert (Path(rows[0]["path"])/"asset.js").read_text()=="original"
    assert prune_backups(tmp_path,apply=True)==[]

def test_editor_exclusions_preserve_preferences(tmp_path):
    directory=tmp_path/".vscode"
    directory.mkdir()
    path=directory/"settings.json"
    path.write_text(json.dumps({"editor.fontSize":15,"files.watcherExclude":{"custom":True}}))
    before=path.read_text()
    assert configure_editor_exclusions(tmp_path)
    assert path.read_text()==before
    assert configure_editor_exclusions(tmp_path,apply=True)
    data=json.loads(path.read_text())
    assert data["editor.fontSize"]==15
    assert data["files.watcherExclude"]["custom"] is True
    assert data["files.watcherExclude"]["**/.mss/backups/**"] is True
    assert not configure_editor_exclusions(tmp_path)

def test_jsonc_preserved(tmp_path):
    directory=tmp_path/".vscode"
    directory.mkdir()
    path=directory/"settings.json"
    original="{ // keep my comment\n}"
    path.write_text(original)
    with pytest.raises(ValueError):configure_editor_exclusions(tmp_path,apply=True)
    assert path.read_text()==original


@pytest.mark.parametrize("migration",[False,True])
def test_backup_ignore_preserves_custom_rules(tmp_path,migration):
    from pyweb.upgrade_backups import create_backup
    directory=tmp_path/".mss"/"backups"
    directory.mkdir(parents=True)
    ignore=directory/".gitignore"
    original=b"# custom\n!frontend/"
    ignore.write_bytes(original)
    if migration:
        (tmp_path/"frontend-backup-old").mkdir()
        migrate_legacy_backups(tmp_path,apply=True)
    else:create_backup(tmp_path,"frontend")
    assert ignore.read_bytes()==original+b"\n*\n!.gitignore\n"
    create_backup(tmp_path,"backend")
    assert ignore.read_bytes()==original+b"\n*\n!.gitignore\n"

def test_backup_ignore_rejects_hardlink(tmp_path):
    import os
    from pyweb.upgrade_backups import create_backup
    directory=tmp_path/".mss"/"backups"
    directory.mkdir(parents=True)
    target=tmp_path/"original"
    target.write_bytes(b"custom")
    try:os.link(target,directory/".gitignore")
    except (OSError,NotImplementedError):pytest.skip("Hard links unavailable")
    with pytest.raises(ValueError,match="hard-linked"):
        create_backup(tmp_path,"frontend")
    assert target.read_bytes()==b"custom"

def test_backup_ignore_failure_preserves_legacy_source(tmp_path):
    directory=tmp_path/".mss"/"backups"
    directory.mkdir(parents=True)
    (directory/".gitignore").write_bytes(b"x"*(1024*1024+1))
    source=tmp_path/"backend-backup-old"
    source.mkdir()
    (source/"main.py").write_bytes(b"original")
    with pytest.raises(ValueError,match="size limit"):
        migrate_legacy_backups(tmp_path,apply=True)
    assert (source/"main.py").read_bytes()==b"original"


def test_migration_rolls_back_earlier_moves(tmp_path,monkeypatch):
    from pathlib import Path
    first=tmp_path/"backend-backup-first"
    second=tmp_path/"frontend-backup-second"
    for path in (first,second):
        path.mkdir()
        (path/"data").write_bytes(path.name.encode())
    original=Path.rename
    def fail(path,target):
        if path==second:raise OSError("injected migration failure")
        return original(path,target)
    monkeypatch.setattr(Path,"rename",fail)
    with pytest.raises(OSError,match="injected migration failure"):
        migrate_legacy_backups(tmp_path,apply=True)
    for path in (first,second):
        assert (path/"data").read_bytes()==path.name.encode()

def test_migration_preflight_prevents_partial_moves(tmp_path,monkeypatch):
    import pyweb.upgrade_backups as backups
    first=tmp_path/"backend-backup-first"
    second=tmp_path/"frontend-backup-second"
    first.mkdir()
    second.mkdir()
    original=backups.backup_directory
    def fail(root,kind,*,create=False):
        if kind=="frontend" and create:raise OSError("destination unavailable")
        return original(root,kind,create=create)
    monkeypatch.setattr(backups,"backup_directory",fail)
    with pytest.raises(OSError,match="destination unavailable"):
        migrate_legacy_backups(tmp_path,apply=True)
    assert first.is_dir() and second.is_dir()


@pytest.mark.parametrize("content",[b'{"editor.fontSize":12,"editor.fontSize":14}',b"x"*(4*1024*1024+1)])
def test_editor_rejects_ambiguous_or_large_settings(tmp_path,content):
    directory=tmp_path/".vscode"
    directory.mkdir()
    path=directory/"settings.json"
    path.write_bytes(content)
    with pytest.raises(ValueError):
        configure_editor_exclusions(tmp_path,apply=True)
    assert path.read_bytes()==content

def test_editor_rejects_hardlinked_settings(tmp_path):
    import os
    directory=tmp_path/".vscode"
    directory.mkdir()
    original=tmp_path/"original.json"
    original.write_bytes(b"{}")
    try:os.link(original,directory/"settings.json")
    except (OSError,NotImplementedError):pytest.skip("Hard links unavailable")
    with pytest.raises(ValueError,match="hard-linked"):
        configure_editor_exclusions(tmp_path,apply=True)
    assert original.read_bytes()==b"{}"

def test_editor_preserves_explicit_false(tmp_path):
    directory=tmp_path/".vscode"
    directory.mkdir()
    path=directory/"settings.json"
    path.write_text(json.dumps({"files.exclude":{"**/.mss/backups/**":False}}))
    configure_editor_exclusions(tmp_path,apply=True)
    assert json.loads(path.read_text())["files.exclude"]["**/.mss/backups/**"] is False
