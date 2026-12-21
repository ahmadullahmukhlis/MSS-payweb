
from pyweb.cli_command_search import command_inventory, command_namespaces, group_commands, exact_command, command_prefix, search_commands, command_search_report, command_catalog_changes, command_catalog_json, require_command_namespace

def test_command_inventory():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert command_inventory(rows)[0]['name']=='make:model'


def test_command_namespaces():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert command_namespaces(rows)==('make',)


def test_group_commands():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert len(group_commands(rows)['make'])==2


def test_exact_command():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert exact_command(rows,'make:model')['description']=='Create model'


def test_command_prefix():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert command_prefix(rows,'make:')==('make:controller','make:model')


def test_search_commands():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert search_commands(rows,'model')[0]['name']=='make:model'


def test_command_search_report():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert command_search_report(rows,'model')['count']==1


def test_command_catalog_changes():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert command_catalog_changes(rows,rows[:1])['removed']==('make:controller',)


def test_command_catalog_json():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert 'make:model' in command_catalog_json(rows)


def test_require_command_namespace():
    rows=[{'name':'make:model','description':'Create model'},{'name':'make:controller','description':'Create controller'}]
    assert len(require_command_namespace(rows,'make'))==2
