import pytest
from pyweb.frontend_build_artifact_verifier import verify_artifacts
def test_verify(tmp_path):
    (tmp_path/"index.html").write_text("hello")
    assert verify_artifacts(tmp_path,["index.html"])=={"index.html":5}
    with pytest.raises(FileNotFoundError):verify_artifacts(tmp_path,["missing.js"])
    with pytest.raises(ValueError):verify_artifacts(tmp_path,["../outside"])
    with pytest.raises(ValueError):verify_artifacts(tmp_path,["index.html"],max_file_bytes=2)
