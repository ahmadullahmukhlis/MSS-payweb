from itertools import repeat
import pytest
from pyweb.boost import ProjectContext
from pyweb.boost_mcp import context_tools

@pytest.mark.parametrize("options",[{"route_names":"abc"},{"route_names":repeat("a")},{"route_names":["a","a"]},{"enabled":["unknown"]},{"maximum":0}])
def test_invalid_options(tmp_path,options):
    with pytest.raises(ValueError):context_tools(ProjectContext(tmp_path),None,**options)

def test_select_tools(tmp_path):
    assert len(context_tools(ProjectContext(tmp_path),None,enabled=["packages"]))==1
