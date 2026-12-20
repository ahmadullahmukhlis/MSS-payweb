import pytest
from pyweb import cli_command_registration_contract as m
import click
def group():
    g=click.Group()
    g.add_command(click.Command("start",help="Start app"))
    return g

def test_command_names():
    assert m.command_names(group())==("start",)

def test_command_metadata():
    assert m.command_metadata(group(),"start")["help"]=="Start app"

def test_public_commands():
    assert m.public_commands(group())==("start",)

def test_deprecated_commands():
    assert m.deprecated_commands(group())==()

def test_missing_commands():
    assert m.missing_commands(group(),["stop"])==("stop",)

def test_unexpected_commands():
    assert m.unexpected_commands(group(),[])==("start",)

def test_undocumented_commands():
    assert m.undocumented_commands(group())==()

def test_registration_report():
    assert m.registration_report(group())["commands"]==("start",)

def test_require_registration_policy():
    with pytest.raises(ValueError):m.require_registration_policy(group(),required=["stop"])

def test_registration_changes():
    assert m.registration_changes(click.Group(),group())["added"]==("start",)
