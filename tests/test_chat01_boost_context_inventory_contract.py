from itertools import repeat
import pytest
from pyweb.boost import ProjectContext

@pytest.mark.parametrize("options",[{"packages":"abc"},{"documents":"docs/a.md"},{"packages":repeat("a")},{"documents":repeat("docs/a.md")},{"documents":["../secret.md"]}])
def test_inventory(tmp_path,options):
    with pytest.raises(ValueError):
        ProjectContext(tmp_path,**options)

def test_selections(tmp_path):
    context=ProjectContext(tmp_path)
    with pytest.raises(ValueError):
        context.select_documents([[]])
    with pytest.raises(ValueError):
        context.select_packages([[]])
    with pytest.raises(ValueError):
        context.snapshot_bytes(None,route_names="route")
