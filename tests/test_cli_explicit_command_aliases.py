import pytest
import click
from click.testing import CliRunner
from pyweb.cli_explicit_command_aliases import install_aliases
def group():
    g=click.Group()
    @click.command()
    @click.option('--name',default='world')
    def greet(name): click.echo('Hello '+name)
    g.add_command(greet)
    return g

def test_alias_invocation():
    g=group();install_aliases(g,{'hi':'greet'})
    assert CliRunner().invoke(g,['hi']).output=='Hello world\n'

def test_options_forwarded():
    g=group();install_aliases(g,{'hi':'greet'})
    assert CliRunner().invoke(g,['hi','--name','Ada']).output=='Hello Ada\n'

def test_original_preserved():
    g=group();install_aliases(g,{'hi':'greet'})
    assert CliRunner().invoke(g,['greet']).exit_code==0

def test_multiple_aliases():
    g=group();assert install_aliases(g,{'z':'greet','a':'greet'})==('a','z')

def test_collision():
    with pytest.raises(ValueError): install_aliases(group(),{'greet':'greet'})

def test_missing_target():
    with pytest.raises(ValueError): install_aliases(group(),{'hi':'missing'})

def test_no_alias_chain():
    with pytest.raises(ValueError): install_aliases(group(),{'hi':'greet','bye':'hi'})

def test_invalid_name():
    with pytest.raises(ValueError): install_aliases(group(),{'Hi':'greet'})

def test_atomic_validation():
    g=group()
    with pytest.raises(ValueError): install_aliases(g,{'hi':'greet','bad':'missing'})
    assert 'hi' not in g.commands

def test_empty_policy():
    with pytest.raises(ValueError): install_aliases(group(),{})
