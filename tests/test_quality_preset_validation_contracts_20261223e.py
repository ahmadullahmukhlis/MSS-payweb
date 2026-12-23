import pytest
from pyweb import quality_presets as m
@pytest.fixture
def root(tmp_path):
    (tmp_path/'pyproject.toml').write_text('[project]\nname="test"\n');return tmp_path

def test_preset_names(root):
    assert m.preset_names()==('standard','strict')

def test_preset_rules(root):
    assert 'B' in m.preset_rules('strict')

def test_preset_document(root):
    assert m.preset_document('strict')['lint']['select'][-1]=='SIM'

def test_preset_rule_changes(root):
    assert 'B' in m.preset_rule_changes('standard','strict')['added']

def test_preset_digest(root):
    assert len(m.preset_digest('standard'))==64

def test_preset_project_status(root):
    assert not any(m.preset_project_status(root).values())

def test_preset_install_plan(root):
    assert m.preset_install_plan(root,'strict')['available']

def test_preset_matches(root):
    m.install_preset(root,'strict');assert m.preset_matches(root,'strict')

def test_preset_confirmed_install(root):
    assert m.preset_confirmed_install(root,'standard',expected=m.preset_digest('standard')).is_file()

def test_preset_require_match(root):
    with pytest.raises(RuntimeError):m.preset_require_match(root,'standard')
