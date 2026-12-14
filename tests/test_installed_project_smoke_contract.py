import runpy
from pathlib import Path
def test_smoke_script_declares_real_application_checks():
    path=Path(__file__).resolve().parents[1]/"scripts/smoke_installed_project.py"
    values=runpy.run_path(str(path))
    compile(values["CHECK"],"installed-project-check","exec")
    assert callable(values["main"])
    assert "/api/auth/session/login" in values["CHECK"]
