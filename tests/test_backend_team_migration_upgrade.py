from pathlib import Path
from importlib.resources import files
import pytest
from pyweb.backend_update import update_backend,ANCHOR,INSTALL,TEAM_MIGRATION,ECOSYSTEM_MIGRATION,FORTIFY_INSTALL

@pytest.fixture
def project(tmp_path):
    main=tmp_path/"main.py"
    main.write_text(ANCHOR+"\n"+INSTALL+"\n"+FORTIFY_INSTALL+"\n# custom code\n")
    migrations=tmp_path/"database/migrations"
    migrations.mkdir(parents=True)
    template=files("pyweb").joinpath("templates","application","database","migrations",ECOSYSTEM_MIGRATION+".tmpl")
    (migrations/ECOSYSTEM_MIGRATION).write_bytes(template.read_bytes())
    return tmp_path,migrations

def test_preview_missing_migration(project):
    root,m=project
    assert update_backend(root)["changed"]==["database/migrations/"+TEAM_MIGRATION]
    assert not (m/TEAM_MIGRATION).exists()

def test_install_and_idempotence(project):
    root,m=project
    before=(root/"main.py").read_bytes()
    result=update_backend(root,apply=True)
    assert (m/TEAM_MIGRATION).is_file()
    assert (root/"main.py").read_bytes()==before
    assert (Path(result["backup"])/"main.py").read_bytes()==before
    assert update_backend(root,apply=True)=={"changed":[],"backup":None}

def test_ecosystem_source_preserved(project):
    root,m=project
    before=(m/ECOSYSTEM_MIGRATION).read_bytes()
    update_backend(root,apply=True)
    assert (m/ECOSYSTEM_MIGRATION).read_bytes()==before

def test_custom_migration_rejected(project):
    root,m=project
    p=m/TEAM_MIGRATION;p.write_text("# custom")
    with pytest.raises(ValueError,match="Custom team migration"):update_backend(root,apply=True)
    assert p.read_text()=="# custom"

def test_custom_dependency_rejected(project):
    root,m=project
    p=m/ECOSYSTEM_MIGRATION;p.write_text("# custom")
    with pytest.raises(ValueError,match="Custom ecosystem migration"):update_backend(root,apply=True)
    assert p.read_text()=="# custom"

def test_symlink_destination_rejected(project):
    root,m=project
    p=root/"outside";p.write_text("keep")
    (m/TEAM_MIGRATION).symlink_to(p)
    with pytest.raises(ValueError,match="symlinked"):update_backend(root,apply=True)
    assert p.read_text()=="keep"

def test_symlink_dependency_rejected(project):
    root,m=project
    p=m/ECOSYSTEM_MIGRATION;outside=root/"outside";p.rename(outside);p.symlink_to(outside)
    with pytest.raises(ValueError,match="symlinked"):update_backend(root,apply=True)

def test_no_dependency_no_migration(project):
    root,m=project
    (m/ECOSYSTEM_MIGRATION).unlink()
    assert update_backend(root,apply=True)=={"changed":[],"backup":None}

def test_combined_upgrade(project):
    root,m=project
    (root/"main.py").write_text(ANCHOR+"\n")
    result=update_backend(root,apply=True)
    assert result["changed"]==["main.py","database/migrations/"+TEAM_MIGRATION]
    assert INSTALL in (root/"main.py").read_text()

def test_strict_apply_policy(project):
    root,m=project
    with pytest.raises(ValueError):update_backend(root,apply=1)
    assert not (m/TEAM_MIGRATION).exists()
