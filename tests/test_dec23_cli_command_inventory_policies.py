from pyweb.cli_command_search import *
ROWS=[{"name":"make:model","description":"Create model"},{"name":"make:test","description":"Create test"},{"name":"serve","description":"Start server"}]

def test_command_namespace_tree():
    assert command_namespace_tree(ROWS)["make"]["model"]["__command__"]["name"]=="make:model"

def test_command_exact_or_suggest():
    assert command_exact_or_suggest(ROWS,"serve")["match"]["name"]=="serve"

def test_command_descriptions_missing():
    assert command_descriptions_missing([{"name":"a","description":" "}])==("a",)

def test_command_require_descriptions():
    assert len(command_require_descriptions(ROWS))==3

def test_command_catalog_merge():
    assert len(command_catalog_merge(ROWS[:1],ROWS[1:]))==3

def test_command_catalog_select():
    assert command_catalog_select(ROWS,["serve"])[0]["name"]=="serve"

def test_command_catalog_exclude():
    assert len(command_catalog_exclude(ROWS,["serve"]))==2

def test_command_namespace_report():
    assert command_namespace_report(ROWS,"make")["count"]==2

def test_command_description_changes():
    assert command_description_changes([{"name":"a","description":"A"}],[{"name":"a","description":"B"}])=={"a":{"before":"A","after":"B"}}

def test_command_release_requirements():
    assert command_release_requirements(ROWS,required=["serve"],namespaces=["make"])["ready"]
