import click,pytest
from pyweb.cli_explicit_command_aliases import *
def make():
    g=click.Group();g.add_command(click.Command("run"));install_aliases(g,{"go":"run"});return g
def test_manifest():assert alias_manifest(make(),{"go":"run"})=={"go":"run"}
def test_remove():
    g=make();assert alias_remove_many(g,{"go":"run"})==("go",) and "go" not in g.commands
def test_plan():assert alias_replace_plan(make(),{"go":"run"},{"start":"run"})["added"]==("start",)
def test_replace():
    g=make();alias_replace_registry(g,{"go":"run"},{"start":"run"});assert "start" in g.commands and "go" not in g.commands
def test_snapshot():assert "go" in alias_registry_snapshot(make())
def test_restore():
    g=make();s=alias_registry_snapshot(g);g.commands.clear();alias_restore_registry(g,s);assert "go" in g.commands
def test_transaction():
    g=make()
    with pytest.raises(RuntimeError):
        with alias_transaction(g,{"go":"run"},{"start":"run"}):raise RuntimeError()
    assert "go" in g.commands and "start" not in g.commands
def test_matches():assert not alias_manifest_matches(make(),{"other":"run"})
def test_canonical():assert alias_require_canonical(make(),{"go":"run"})=={"go":"run"}
def test_visible():assert alias_visible_commands(make(),{"go":"run"})==("run",)
