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
    result=install_optional_migrations(root,list(MIGRATIONS),apply=True)
    assert len(result["changed"])==len(MIGRATIONS)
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

@pytest.mark.parametrize("first,second",[("profile-photos","redis-outbox"),("redis-outbox","profile-photos")])
def test_known_same_number_migrations_coexist(setup,first,second):
    root,folder,templates=setup
    install_optional_migrations(root,[first],apply=True)
    preview=install_optional_migrations(root,[second])
    assert len(preview["changed"])==1
    assert not (folder/MIGRATIONS[second]).exists()
    install_optional_migrations(root,[second],apply=True)
    for feature in (first,second):
        name=MIGRATIONS[feature]
        assert (folder/name).read_bytes()==templates.joinpath(name+".tmpl").read_bytes()
    assert len(install_optional_migrations(root,[first,second])["unchanged"])==2

def test_modified_known_sibling_refused(setup):
    root,folder,_=setup
    path=folder/MIGRATIONS["profile-photos"]
    path.write_text("# custom")
    with pytest.raises(ValueError,match="collision"):
        install_optional_migrations(root,["redis-outbox"],apply=True)
    assert path.read_text()=="# custom"
    assert not (folder/MIGRATIONS["redis-outbox"]).exists()

def test_symlinked_known_sibling_refused(setup):
    root,folder,_=setup
    (folder/MIGRATIONS["profile-photos"]).symlink_to(root/"missing")
    with pytest.raises(ValueError,match="collision"):
        install_optional_migrations(root,["redis-outbox"])

def test_profile_photo_cli(setup,monkeypatch):
    from pyweb.cli import main
    root,folder,_=setup;monkeypatch.chdir(root)
    main(["backend:install-migrations","profile-photos","redis-outbox","--apply"])
    assert (folder/MIGRATIONS["profile-photos"]).is_file()
    assert (folder/MIGRATIONS["redis-outbox"]).is_file()

@pytest.mark.parametrize("first,second",[("authorization","scoped-features"),("scoped-features","authorization")])
def test_authorization_schema_coexists(setup,first,second):
    root,folder,templates=setup
    install_optional_migrations(root,[first],apply=True)
    result=install_optional_migrations(root,[second])
    assert result["changed"]==["database/migrations/"+MIGRATIONS[second]]
    assert not (folder/MIGRATIONS[second]).exists()
    install_optional_migrations(root,[second],apply=True)
    assert len(install_optional_migrations(root,[first,second])["unchanged"])==2
    for feature in (first,second):
        name=MIGRATIONS[feature]
        assert (folder/name).read_bytes()==templates.joinpath(name+".tmpl").read_bytes()

def test_authorization_custom_sibling_rejected(setup):
    root,folder,_=setup
    (folder/MIGRATIONS["scoped-features"]).write_text("# custom")
    with pytest.raises(ValueError,match="collision"):
        install_optional_migrations(root,["authorization"],apply=True)
    assert not (folder/MIGRATIONS["authorization"]).exists()

def test_authorization_cli(setup,monkeypatch):
    from pyweb.cli import main
    root,folder,_=setup;monkeypatch.chdir(root)
    main(["backend:install-migrations","authorization"])
    assert not (folder/MIGRATIONS["authorization"]).exists()
    main(["backend:install-migrations","authorization","--apply"])
    assert (folder/MIGRATIONS["authorization"]).is_file()
