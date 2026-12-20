import pytest
from pyweb.frontend_build_artifact_verifier import verify_artifacts
@pytest.fixture
def build(tmp_path):
    (tmp_path/"a.js").write_bytes(b"abc")
    (tmp_path/"b.js").write_bytes(b"de")
    return tmp_path
def test_exact(build):assert verify_artifacts(build,["a.js","b.js"],max_total_bytes=5)=={"a.js":3,"b.js":2}
def test_total(build):
    with pytest.raises(ValueError):verify_artifacts(build,["a.js","b.js"],max_total_bytes=4)
def test_generator(build):assert verify_artifacts(build,iter(["a.js"]))=={"a.js":3}
def test_limit(build):
    with pytest.raises(ValueError):verify_artifacts(build,["a.js","b.js"],maximum=1)
def test_file_budget(build):
    with pytest.raises(ValueError):verify_artifacts(build,["a.js"],max_file_bytes=2)
def test_missing(build):
    with pytest.raises(FileNotFoundError):verify_artifacts(build,["x.js"])
@pytest.mark.parametrize("names",[["a.js","a.js"],["./a.js"],["../a.js"],"a.js"])
def test_invalid(build,names):
    with pytest.raises(ValueError):verify_artifacts(build,names)
