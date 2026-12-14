import pytest
from pyweb.release_changelog_version_gate import verify_changelog
def test_changelog(tmp_path):
    path=tmp_path/"CHANGELOG.md"
    path.write_text("## [1.0.0]\n- New release\n## [0.9.0]\n- Older release\n")
    assert verify_changelog(path,"1.0.0")=="1.0.0"
    with pytest.raises(ValueError):verify_changelog(path,"2.0.0")
