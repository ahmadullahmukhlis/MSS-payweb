import click
from pyweb.cli_explicit_command_aliases import install_aliases

def _scope(g):
    with alias_scope(g,{'m':'make'}): assert 'm' in g.commands
    return 'm' not in g.commands

from pyweb.cli_explicit_command_aliases import validate_aliases, alias_plan, alias_targets, require_alias, remove_alias, alias_scope, aliases_for, alias_registry_report, alias_changes, install_aliases_checked

def test_validate_aliases():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert validate_aliases(g,{'m':'make'})=={'m':'make'}


def test_alias_plan():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert alias_plan(g,{'m':'make'})==({'alias':'m','target':'make'},)


def test_alias_targets():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert (install_aliases(g,{'m':'make'}) and alias_targets(g))==(('m','make'),)


def test_require_alias():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert (install_aliases(g,{'m':'make'}) and require_alias(g,'m','make')) is g.commands['make']


def test_remove_alias():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert (install_aliases(g,{'m':'make'}) and remove_alias(g,'m','make'))=='m'


def test_alias_scope():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert _scope(g)


def test_aliases_for():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert (install_aliases(g,{'m':'make'}) and aliases_for(g,'make'))==('m',)


def test_alias_registry_report():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert alias_registry_report(g,{'m':'make'})['aliases']==1


def test_alias_changes():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert alias_changes({}, {'m':'make'})['added']==('m',)


def test_install_aliases_checked():
    g=click.Group();g.add_command(click.Command('make',callback=lambda:None))
    assert install_aliases_checked(g,{'m':'make'})==('m',)
