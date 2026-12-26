import ast
from importlib.resources import files
import pytest
from pyweb.backend_update import update_backend

def project(root):
    main=root/"main.py"
    main.write_text("app.include_router(auth.router,prefix='/api')\n")
    directory=root/"database"/"migrations"
    directory.mkdir(parents=True)
    return main,directory

def test_upgrade_preview_apply_and_idempotency(tmp_path):
    main,directory=project(tmp_path)
    before=main.read_bytes()
    options=dict(teams=True,profile_photos=True,personal_tokens=True)
    plan=update_backend(tmp_path,**options)
    assert plan["changed"]==["main.py","database/migrations/0017_profile_photos.py"]
    assert main.read_bytes()==before
    assert not list(directory.iterdir())
    result=update_backend(tmp_path,apply=True,**options)
    assert result["changed"]==plan["changed"]
    assert result["backup"]
    from pathlib import Path
    assert (Path(result["backup"])/"main.py").read_bytes()==before
    ast.parse(main.read_text())
    assert main.read_text().count("install_profile_photos_from_env(app,auth)")==1
    assert main.read_text().count("install_personal_tokens_from_env(app,auth)")==1
    assert update_backend(tmp_path,apply=True,**options)["changed"]==[]

def test_custom_migration_collision_is_non_destructive(tmp_path):
    main,directory=project(tmp_path)
    before=main.read_bytes()
    custom=directory/"0017_custom.py"
    custom.write_text("# application-owned migration")
    with pytest.raises(ValueError,match="0017"):
        update_backend(tmp_path,apply=True,profile_photos=True)
    assert main.read_bytes()==before
    assert custom.read_text()=="# application-owned migration"

def test_generated_conditional_photo_installer_not_duplicated(tmp_path):
    main,directory=project(tmp_path)
    main.write_text(files("pyweb").joinpath("templates","application","main.py.tmpl").read_text())
    result=update_backend(tmp_path,profile_photos=True,personal_tokens=True,account_services=True,teams=True)
    assert "main.py" not in result["changed"]
