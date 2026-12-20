import pytest
from pyweb.release_package_metadata_contract import verify_metadata
BASE='[project]\nname="demo"\nversion="1"\nrequires-python=">=3.11"\ndescription="demo"\n[project.scripts]\ndemo="demo.cli:main"\n'
def verify(tmp_path,content=BASE,**kw):
    p=tmp_path/"pyproject.toml"
    p.write_text(content,encoding="utf-8")
    return verify_metadata(p,name="demo",version="1",**kw)
def test_exact_bytes(tmp_path): assert verify(tmp_path,max_bytes=len(BASE.encode()))["name"]=="demo"
def test_byte_limit(tmp_path):
    with pytest.raises(ValueError): verify(tmp_path,max_bytes=1)
def test_boolean_limit(tmp_path):
    with pytest.raises(ValueError): verify(tmp_path,max_bytes=True)
def test_invalid_toml(tmp_path):
    with pytest.raises(ValueError): verify(tmp_path,"[project")
def test_missing_project(tmp_path):
    with pytest.raises(ValueError): verify(tmp_path,"[other]")
def test_blank_description(tmp_path):
    with pytest.raises(ValueError): verify(tmp_path,BASE.replace('description="demo"','description=" "'))
def test_python_match(tmp_path): assert verify(tmp_path,requires_python=">=3.11")["requires_python"]==">=3.11"
def test_python_mismatch(tmp_path):
    with pytest.raises(ValueError): verify(tmp_path,requires_python=">=3.12")
def test_script_match(tmp_path): assert verify(tmp_path,required_scripts={"demo":"demo.cli:main"})["name"]=="demo"
def test_script_mismatch(tmp_path):
    with pytest.raises(ValueError): verify(tmp_path,required_scripts={"demo":"wrong:main"})
