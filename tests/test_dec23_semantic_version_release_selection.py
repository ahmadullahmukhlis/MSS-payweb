import pytest
from pyweb import support_semantic_version_contract as v

def test_release_policies():
    assert v.version_without_prerelease("1.2.3-rc.1+abc")=="1.2.3"
    assert v.version_with_build("1.2.3-rc.1","abc","01")=="1.2.3-rc.1+abc.01"
    assert v.version_with_prerelease("1.2.3+abc","rc","2")=="1.2.3-rc.2"
    assert v.version_latest(["1.0.0","2.0.0-rc.1"],stable_only=True)=="1.0.0"
    assert v.version_earliest(["1.0.0","1.0.0-rc.1"])=="1.0.0-rc.1"
    assert v.version_compatible_caret("1.9.0","1.2.3")
    assert not v.version_compatible_caret("0.3.0","0.2.3")
    assert v.version_compatible_tilde("1.2.9","1.2.3")
    assert not v.version_compatible_tilde("1.3.0","1.2.3")
    assert v.version_change_type("1.0.0","1.1.0")=="minor"
    assert v.version_change_type("1.0.0-rc.1","1.0.0")=="prerelease"
    assert v.version_select_range(["2.0.0","1.2.0","1.0.0"],"1.0.0","2.0.0")==["1.0.0","1.2.0"]
    assert v.version_next_prerelease("1.2.3-rc.2+abc")=="1.2.3-rc.3"
    with pytest.raises(ValueError): v.version_with_prerelease("1.2.3","01")
    with pytest.raises(ValueError): v.version_select_range([],"2.0.0","1.0.0")
