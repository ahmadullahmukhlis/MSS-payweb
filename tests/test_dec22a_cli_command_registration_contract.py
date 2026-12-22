import click,pytest
from pyweb.cli_command_registration_contract import *
def make(*,required=False,extra=False):
    g=click.Group()
    @g.command()
    @click.option("--name",required=required)
    def run(name):pass
    if extra:g.add_command(click.Command("other"))
    return g
def test_inventory():assert command_option_inventory(make(),"run")["name"]["flags"]==("--name",)
def test_names():assert command_option_names(make(),"run")==("name",)
def test_required_missing():
    with pytest.raises(ValueError):command_require_options(make(),"run",["bad"])
def test_flags():assert command_flag_map(make(),"run")=={"--name":"name"}
def test_required():assert command_required_options(make(required=True),"run")==("name",)
def test_changes():assert command_option_changes(make(),make(required=True),"run")["changed"]==("name",)
def test_breaking():assert command_breaking_options(make(),make(required=True),"run")["new_required"]==("name",)
def test_release():assert command_release_compatibility(make(extra=True),make())["removed"]==("other",)
def test_gate():
    with pytest.raises(ValueError):require_cli_compatibility(make(),make(required=True))
def test_snapshot():assert "run" in command_contract_snapshot(make())
