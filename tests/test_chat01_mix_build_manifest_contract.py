import subprocess
from types import SimpleNamespace
import pytest
from pyweb.mix import AssetBuild

@pytest.fixture
def build(tmp_path):
    frontend=tmp_path/"frontend"
    frontend.mkdir()
    (frontend/"dist").mkdir()
    (frontend/"package.json").write_text('{"scripts":{"build":"echo ok"}}')
    return AssetBuild(tmp_path)

def test_runner(build):
    with pytest.raises(TypeError):
        build.run(runner=None)

def test_duplicate_json(build):
    (build.workspace/"package.json").write_text('{"scripts":{},"scripts":{"build":"echo ok"}}')
    with pytest.raises(ValueError):
        build.run(runner=lambda *a,**k:pytest.fail("unexpected execution"))

def test_runner_failure(build):
    with pytest.raises(subprocess.CalledProcessError):
        build.run(runner=lambda *a,**k:SimpleNamespace(returncode=2))

def test_duplicates(build):
    with pytest.raises(ValueError):
        build.manifest(["a.js","a.js"])

def test_budget(build):
    (build.workspace/"dist"/"a.js").write_bytes(b"abc")
    with pytest.raises(ValueError):
        build.manifest(["a.js"],max_bytes=2)
