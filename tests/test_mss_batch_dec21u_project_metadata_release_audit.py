from pyweb import release_package_metadata_contract as m
import pytest
p={'name':'demo','version':'1.0','description':'demo package','requires-python':'>=3.11','scripts':{'demo':'demo.cli:main'},'dependencies':['httpx>=0.28']}
@pytest.fixture
def path(tmp_path):
    f=tmp_path/'pyproject.toml'
    f.write_text('[project]\nname="demo"\nversion="1.0"\ndescription="demo package"\nrequires-python=">=3.11"\ndependencies=["httpx>=0.28"]\n[project.scripts]\ndemo="demo.cli:main"\n')
    return f

def test_load_project_metadata(path):
    assert m.load_project_metadata(path)==p

def test_metadata_identity(path):
    assert m.metadata_identity(p)['name']=='demo'

def test_metadata_scripts(path):
    assert m.metadata_scripts(p)=={'demo':'demo.cli:main'}

def test_metadata_dependencies(path):
    assert m.metadata_dependencies(p)==('httpx>=0.28',)

def test_metadata_optional_groups(path):
    assert m.metadata_optional_groups(p)=={}

def test_metadata_missing_fields(path):
    assert m.metadata_missing_fields(p,['license'])==('license',)

def test_metadata_script_diff(path):
    assert m.metadata_script_diff(p,{})['removed']==('demo',)

def test_metadata_dependency_diff(path):
    assert m.metadata_dependency_diff({},p)['added']==('httpx>=0.28',)

def test_metadata_release_report(path):
    assert m.metadata_release_report(path)['dependency_count']==1

def test_metadata_require_scripts(path):
    assert m.metadata_require_scripts(p,{'demo':'demo.cli:main'})==p['scripts']
