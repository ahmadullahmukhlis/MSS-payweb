import pytest
from pyweb.release_installed_resource_contract import verify_resources
def test_resources(tmp_path):
    (tmp_path/"template.txt").write_text("demo")
    lookup=lambda package:tmp_path
    assert verify_resources("demo",["template.txt"],root_lookup=lookup)==["template.txt"]
    with pytest.raises(FileNotFoundError):verify_resources("demo",["missing"],root_lookup=lookup)
    with pytest.raises(ValueError):verify_resources("demo",["../outside"],root_lookup=lookup)
