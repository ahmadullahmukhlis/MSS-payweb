import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/console/src"))
    return importlib.import_module("mss_pyweb_console")
@pytest.fixture
def console(pkg):
    class Example(pkg.Command):
        name="jobs:run";aliases=("jobs:start",)
        def handle(self,args):return 0
    c=pkg.Console();c.register(Example());return c
def test_primary(pkg,console):assert pkg.command_names(console)==("jobs:run",)
def test_alias(pkg,console):assert pkg.command_names(console,include_aliases=True)==("jobs:run","jobs:start")
def test_namespace(pkg,console):assert pkg.command_names(console,namespace="jobs")==("jobs:run",)
def test_other(pkg,console):assert pkg.command_names(console,namespace="db")==()
def test_empty(pkg):assert pkg.command_names(pkg.Console())==()
def test_budget(pkg,console):
    with pytest.raises(ValueError):pkg.command_names(console,maximum=1)
def test_bool(pkg,console):
    with pytest.raises(ValueError):pkg.command_names(console,include_aliases=1)
def test_bad_namespace(pkg,console):
    with pytest.raises(ValueError):pkg.command_names(console,namespace="")
def test_call(pkg,console):assert console.call("jobs:run")==0
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
