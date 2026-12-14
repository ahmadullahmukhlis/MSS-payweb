import io,tarfile,pytest
from pyweb.release_sdist_content_contract import verify_sdist
def test_sdist(tmp_path):
    path=tmp_path/"demo.tar.gz"
    def make(names):
        with tarfile.open(path,"w:gz") as t:
            for name in names:
                info=tarfile.TarInfo(name)
                info.size=1
                t.addfile(info,io.BytesIO(b"x"))
    make(["demo/pyproject.toml","demo/PKG-INFO"])
    assert verify_sdist(path)=={"files":2,"bytes":2}
    make(["demo/pyproject.toml","demo/PKG-INFO","../outside"])
    with pytest.raises(ValueError):verify_sdist(path)
