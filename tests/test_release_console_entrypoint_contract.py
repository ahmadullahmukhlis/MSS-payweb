import pytest
from types import SimpleNamespace
from pyweb.release_console_entrypoint_contract import verify_entrypoints
def test_entries():
    lookup=lambda name:SimpleNamespace(entry_points=[SimpleNamespace(group="console_scripts",name="demo",value="demo.cli:app")])
    assert verify_entrypoints("demo",{"demo":"demo.cli:app"},lookup=lookup)=={"demo":"demo.cli:app"}
    with pytest.raises(ValueError):verify_entrypoints("demo",{"demo":"demo.cli:other"},lookup=lookup)
