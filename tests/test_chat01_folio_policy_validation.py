import pytest
from pyweb.folio_policies import page_policy_callbacks,page_policy_prefix,policy_page_router

def test_duplicates():
    fn=lambda:None
    with pytest.raises(ValueError):page_policy_callbacks([fn,fn])
    with pytest.raises(ValueError):policy_page_router(None,authorize=fn,shared_dependencies=[fn,fn])

@pytest.mark.parametrize("prefix",["/bad\n","/"+"a"*513])
def test_prefix(prefix):
    with pytest.raises(ValueError):page_policy_prefix(None,prefix,[])
