import importlib.util,tomllib
from pathlib import Path
def test_companion_exports_and_version():
    root=Path(__file__).resolve().parents[1]
    package=root/"packages/passport"
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    meta=tomllib.loads((package/"pyproject.toml").read_text())["project"]
    assert meta["version"]==core["version"]
    assert meta["dependencies"]==["mss-pyweb=="+core["version"]]
    spec=importlib.util.spec_from_file_location("companion_passport",package/"src/mss_pyweb_passport/__init__.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.__all__ and all(hasattr(module,n) for n in module.__all__)
