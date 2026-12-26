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
