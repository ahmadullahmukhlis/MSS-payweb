import pytest
from pyweb.boost import ProjectContext

@pytest.mark.parametrize("options",[{"packages":["a","a"]},{"documents":["docs/a.md","docs/a.md"]}])
def test_duplicate_context(tmp_path,options):
    with pytest.raises(ValueError):ProjectContext(tmp_path,**options)
