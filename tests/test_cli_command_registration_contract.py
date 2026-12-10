import click,pytest
from pyweb.cli_command_registration_contract import verify_commands
def test_commands():
    @click.group()
    def cli():pass
    @cli.command()
    def install():pass
    assert verify_commands(cli,["install"])==["install"]
    with pytest.raises(ValueError):verify_commands(cli,["missing"])
