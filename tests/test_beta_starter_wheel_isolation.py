import importlib.util
from pathlib import Path


def test_smoke_ignores_python_path_and_home_overrides():
    spec=importlib.util.spec_from_file_location("smoke",Path(__file__).resolve().parents[1]/"scripts/beta_starter_smoke.py")
    smoke=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(smoke)
    assert smoke.clean_environment({"PYTHONPATH":"/source","PYTHONHOME":"/wrong","PATH":"/bin"})=={"PATH":"/bin"}
    assert "-I" in smoke.CLI
    assert "sys.path.insert(0,str(Path.cwd()))" in smoke.HEALTH_CHECK
