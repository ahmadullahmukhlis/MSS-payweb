import ast
import pytest
from pyweb.backend_update import update_backend,ANCHOR,INSTALL,FORTIFY_INSTALL

def project(tmp_path,content=None):
    main=tmp_path/"main.py"
    main.write_text(content if content is not None else ANCHOR+"\n"+INSTALL+"\n"+FORTIFY_INSTALL+"\n")
    return main

def test_preview_apply_backup_and_idempotency(tmp_path):
    main=project(tmp_path)
    original=main.read_text()
    preview=update_backend(tmp_path,account_services=True,teams=True)
    assert preview=={"changed":["main.py"],"backup":None}
    assert main.read_text()==original
    result=update_backend(tmp_path,apply=True,account_services=True,teams=True)
    assert result["changed"]==["main.py"]
    from pathlib import Path
    assert (Path(result["backup"])/"main.py").read_text()==original
    code=main.read_text();ast.parse(code)
    for name in ("install_authorization","install_account_security","install_jetstream_from_env"):
        assert code.count(name+"(app,auth)")==1
        assert code.index("install_fortify(app,auth")<code.index(name+"(app,auth)")
    assert "mutation_policy" not in code
    assert update_backend(tmp_path,account_services=True,teams=True)["changed"]==[]

def test_shared_admission_is_fortify(tmp_path):
    main=project(tmp_path,ANCHOR+"\n"+INSTALL+"\nfrom pyweb.shared_admission import install_shared_admission\ninstall_shared_admission(app,auth)\n")
    assert update_backend(tmp_path)["changed"]==[]
    update_backend(tmp_path,apply=True,account_services=True)
    code=main.read_text()
    assert "install_fortify(" not in code
    assert code.index("install_shared_admission(app,auth)")<code.index("install_authorization(app,auth)")

def test_existing_team_installer_not_duplicated(tmp_path):
    main=project(tmp_path,ANCHOR+"\n"+INSTALL+"\n"+FORTIFY_INSTALL+"\ninstall_teams_from_env(app,auth)\n")
    assert update_backend(tmp_path,teams=True)["changed"]==[]
    assert "install_jetstream_from_env" not in main.read_text()

def test_custom_nested_anchor_refused(tmp_path):
    main=project(tmp_path,ANCHOR+"\n"+INSTALL+"\nif custom:\n    install_fortify(app,auth)\n")
    original=main.read_text()
    with pytest.raises(ValueError):update_backend(tmp_path,account_services=True,apply=True)
    assert main.read_text()==original

def test_default_does_not_enable_optional_services(tmp_path):
    main=project(tmp_path,ANCHOR+"\n")
    update_backend(tmp_path,apply=True)
    code=main.read_text()
    assert "install_fortify(" in code
    assert "install_authorization(" not in code and "install_jetstream_from_env(" not in code
    with pytest.raises(ValueError):update_backend(tmp_path,account_services=1)
