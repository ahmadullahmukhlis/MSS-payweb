import pytest
from pyweb.folio_policies import policy_page_router

def test_invalid_shared_dependencies(tmp_path):
    with pytest.raises(ValueError):
        policy_page_router(tmp_path, authorize=lambda *args: True, shared_dependencies=[None])
