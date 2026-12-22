import click
import pytest
from pyweb.cli_command_registration_contract import (command_parameter_contract,command_option_flags,command_required_parameters,command_argument_names,command_parameter_snapshot,command_parameter_changes,command_flag_coverage,require_command_flags,command_contract_digest,command_contract_report)

@click.group()
def cli():
    pass

@cli.command()
@click.argument("name")
@click.option("--force",is_flag=True)
def build(name,force):
    pass

def test_parameters():
    assert len(command_parameter_contract(cli,"build"))==2

def test_flags():
    assert "--force" in command_option_flags(cli,"build")

def test_required():
    assert "name" in command_required_parameters(cli,"build")

def test_arguments():
    assert command_argument_names(cli,"build")==("name",)

def test_snapshot():
    assert "build" in command_parameter_snapshot(cli)

def test_changes():
    assert command_parameter_changes({},{"build":()})["added"]==("build",)

def test_coverage():
    assert command_flag_coverage(cli,{"build":["--force"]})=={"build":()}

def test_require():
    with pytest.raises(ValueError):
        require_command_flags(cli,{"build":["--missing"]})

def test_digest():
    assert len(command_contract_digest(cli))==64

def test_report():
    assert command_contract_report(cli)["parameters"]==2
