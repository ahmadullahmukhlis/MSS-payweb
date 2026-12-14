import pytest
from pyweb.release_package_metadata_contract import verify_metadata
def test_metadata(tmp_path):
    p=tmp_path/"pyproject.toml"
    p.write_text('[project]\nname="demo"\nversion="1.0"\nrequires-python=">=3.11"\ndescription="Demo"\n')
    assert verify_metadata(p,name="demo",version="1.0")["version"]=="1.0"
    with pytest.raises(ValueError):verify_metadata(p,name="demo",version="2.0")
