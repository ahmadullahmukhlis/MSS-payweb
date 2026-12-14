from types import SimpleNamespace
import pytest
from pyweb.quality_changed import changed
def test_nul_delimited_paths(tmp_path):
    (tmp_path/"a b.py").write_text("")
    (tmp_path/"readme.md").write_text("")
    def runner(args,**kw):
        assert args[-1]=="--" and kw["check"] is True
        return SimpleNamespace(stdout=b"a b.py\x00readme.md\x00missing.py\x00")
    assert changed(tmp_path,runner=runner)==("a b.py",)
    with pytest.raises(ValueError):changed(tmp_path,base="--output=x",runner=runner)
