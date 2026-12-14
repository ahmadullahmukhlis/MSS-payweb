import tomllib,importlib.util
from pathlib import Path
def test_livewire_companion_api_and_version():
    root=Path(__file__).resolve().parents[1]
    package=root/"packages/livewire"
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    meta=tomllib.loads((package/"pyproject.toml").read_text())["project"]
    assert meta["version"]==core["version"]
    assert meta["dependencies"]==["mss-pyweb=="+core["version"]]
    spec=importlib.util.spec_from_file_location("companion_livewire",package/"src/mss_pyweb_livewire/__init__.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.__all__ and all(hasattr(module,n) for n in module.__all__)
