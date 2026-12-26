from importlib.resources import files
from unittest.mock import patch
import pytest
from pyweb.backend_optional_migrations import install_optional_migrations,MIGRATIONS,ANCHOR

@pytest.fixture
def setup(tmp_path):
    root=tmp_path
    (root/"main.py").write_text("# existing project")
    folder=root/"database"/"migrations"
    folder.mkdir(parents=True)
    templates=files("pyweb").joinpath("templates","application","database","migrations")
    (folder/ANCHOR).write_bytes(templates.joinpath(ANCHOR+".tmpl").read_bytes())
    return root,folder,templates

def test_preview_no_writes(setup):
    root,folder,_=setup
    result=install_optional_migrations(root,["redis-outbox"])
    assert result["changed"]==["database/migrations/"+MIGRATIONS["redis-outbox"]]
    assert not (folder/MIGRATIONS["redis-outbox"]).exists()

def test_apply_exact_templates(setup):
    root,folder,templates=setup
    result=install_optional_migrations(root,["experiments","redis-outbox"],apply=True)
    assert len(result["changed"])==2
    for filename in MIGRATIONS.values():
        assert (folder/filename).read_bytes()==templates.joinpath(filename+".tmpl").read_bytes()

def test_idempotence(setup):
    root,folder,_=setup
    install_optional_migrations(root,["experiments"],apply=True)
    result=install_optional_migrations(root,["experiments"],apply=True)
    assert not result["changed"] and len(result["unchanged"])==1

def test_custom_preserved(setup):
    root,folder,_=setup
    destination=folder/MIGRATIONS["experiments"]
    destination.write_text("# custom")
    with pytest.raises(ValueError):install_optional_migrations(root,["redis-outbox","experiments"],apply=True)
    assert destination.read_text()=="# custom"
    assert not (folder/MIGRATIONS["redis-outbox"]).exists()

def test_collision(setup):
    root,folder,_=setup
    (folder/"0018_custom.py").touch()
    with pytest.raises(ValueError,match="collision"):install_optional_migrations(root,["experiments"],apply=True)

def test_anchor_required(setup):
    root,folder,_=setup
    (folder/ANCHOR).write_text("# custom")
    with pytest.raises(ValueError,match="Unrecognized"):install_optional_migrations(root,["experiments"])

def test_symlink_refused(setup):
    root,folder,_=setup
    (folder/MIGRATIONS["experiments"]).symlink_to(root/"missing")
    with pytest.raises(ValueError):install_optional_migrations(root,["experiments"],apply=True)

def test_selection_validation(setup):
    root,folder,_=setup
    for names in ([],["unknown"],["experiments","experiments"],"experiments"):
        with pytest.raises(ValueError):install_optional_migrations(root,names)

def test_rollback_created_files(setup):
    from pathlib import Path
    root,folder,_=setup
    original=Path.open
    def opening(path,*args,**kwargs):
        if path.name==MIGRATIONS["experiments"] and args and args[0]=="xb":raise OSError("disk failure")
        return original(path,*args,**kwargs)
    with patch.object(Path,"open",opening),pytest.raises(OSError):
        install_optional_migrations(root,["redis-outbox","experiments"],apply=True)
    assert not (folder/MIGRATIONS["redis-outbox"]).exists()

def test_cli_preview_and_apply(setup,monkeypatch):
    from pyweb.cli import main
    root,folder,_=setup;monkeypatch.chdir(root)
    main(["backend:install-migrations","experiments"])
    assert not (folder/MIGRATIONS["experiments"]).exists()
    main(["backend:install-migrations","experiments","--apply"])
    assert (folder/MIGRATIONS["experiments"]).is_file()
