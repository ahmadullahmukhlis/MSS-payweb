import tomllib
from pathlib import Path
def test_sanctum_companion_pins_core():
    root=Path(__file__).resolve().parents[1]
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    pkg=tomllib.loads((root/"packages/sanctum/pyproject.toml").read_text())["project"]
    assert pkg["version"]==core["version"]
    assert pkg["dependencies"]==["mss-pyweb=="+core["version"]]
    assert (root/"packages/sanctum/src/mss_pyweb_sanctum/__init__.py").is_file()
