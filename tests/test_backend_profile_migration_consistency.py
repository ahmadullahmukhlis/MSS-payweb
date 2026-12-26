from importlib.resources import files
from pathlib import Path
import pytest
from pyweb.backend_update import update_backend,ANCHOR,INSTALL,FORTIFY_INSTALL

PHOTO="0017_profile_photos.py"
REDIS="0017_redis_job_outbox.py"
@pytest.fixture
def project(tmp_path):
    main=tmp_path/"main.py"
    main.write_text(ANCHOR+"\n"+INSTALL+"\n"+FORTIFY_INSTALL+"\n")
    folder=tmp_path/"database"/"migrations";folder.mkdir(parents=True)
    templates=files("pyweb").joinpath("templates","application","database","migrations")
    return tmp_path,main,folder,templates

def test_known_redis_sibling_and_backup(project):
    root,main,folder,templates=project
    redis=folder/REDIS;redis.write_bytes(templates.joinpath(REDIS+".tmpl").read_bytes())
    before=main.read_bytes()
    preview=update_backend(root,profile_photos=True)
    assert preview["changed"]==["main.py","database/migrations/"+PHOTO]
    assert main.read_bytes()==before and not (folder/PHOTO).exists()
    applied=update_backend(root,profile_photos=True,apply=True)
    assert (Path(applied["backup"])/"main.py").read_bytes()==before
    assert (folder/PHOTO).read_bytes()==templates.joinpath(PHOTO+".tmpl").read_bytes()
    assert redis.read_bytes()==templates.joinpath(REDIS+".tmpl").read_bytes()
    assert update_backend(root,profile_photos=True)["changed"]==[]

@pytest.mark.parametrize("name",[REDIS,"0017_custom.py"])
def test_custom_collision_no_partial_write(project,name):
    root,main,folder,_=project
    before=main.read_bytes();(folder/name).write_text("# custom")
    with pytest.raises(ValueError,match="collision"):update_backend(root,profile_photos=True,apply=True)
    assert main.read_bytes()==before and not (folder/PHOTO).exists()

def test_symlinked_sibling(project):
    root,main,folder,_=project
    (folder/REDIS).symlink_to(root/"missing")
    with pytest.raises(ValueError,match="collision"):update_backend(root,profile_photos=True)

def test_generated_conditional_photo_mount(project):
    root,main,folder,templates=project
    with main.open("a") as f:f.write("if os.getenv('PYWEB_PROFILE_PHOTOS','false').lower()=='true':\n    from pyweb.profile_photos import install_profile_photos\n    install_profile_photos(app,auth)\n")
    (folder/PHOTO).write_bytes(templates.joinpath(PHOTO+".tmpl").read_bytes())
    assert update_backend(root,profile_photos=True)["changed"]==[]

def test_explicit_token_registry_not_reinstalled(project):
    root,main,_,_=project
    with main.open("a") as f:f.write("registry=install_personal_access(app,auth,allowed=['read'],authorize=policy)\n")
    assert update_backend(root,personal_tokens=True)["changed"]==[]
