import io,tarfile
import pytest
from pyweb.release_sdist_content_contract import verify_sdist
def archive(tmp_path,names=("demo/pyproject.toml","demo/PKG-INFO")):
    p=tmp_path/"demo.tar.gz"
    with tarfile.open(p,"w:gz") as t:
        for name in names:
            item=tarfile.TarInfo(name)
            item.size=1
            t.addfile(item,io.BytesIO(b"x"))
    return p
def test_forbidden_absent(tmp_path): assert verify_sdist(archive(tmp_path),forbidden=["secret.txt"])["files"]==2
def test_forbidden_present(tmp_path):
    with pytest.raises(ValueError): verify_sdist(archive(tmp_path,("demo/pyproject.toml","demo/PKG-INFO","demo/secret.txt")),forbidden=["secret.txt"])
def test_conflict(tmp_path):
    with pytest.raises(ValueError): verify_sdist(archive(tmp_path),forbidden=["PKG-INFO"])
def test_root_file(tmp_path):
    with pytest.raises(ValueError): verify_sdist(archive(tmp_path,("demo",)),required=[])
def test_alias(tmp_path):
    with pytest.raises(ValueError): verify_sdist(archive(tmp_path,("demo/./PKG-INFO",)),required=[])
def test_required_generator(tmp_path): assert verify_sdist(archive(tmp_path),required=iter(["PKG-INFO"]))["files"]==2
@pytest.mark.parametrize("opts",[{"required":"PKG-INFO"},{"required":["../x"]},{"max_members":True},{"max_bytes":0}])
def test_preflight(tmp_path,opts):
    with pytest.raises(ValueError): verify_sdist(tmp_path/"not-opened.tar.gz",**opts)
