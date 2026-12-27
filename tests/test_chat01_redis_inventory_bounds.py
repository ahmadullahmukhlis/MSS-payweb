import pytest
from pyweb.redis_queue_inventory import authorized_inventory
def test_invalid_queue():
    with pytest.raises(TypeError):authorized_inventory(None,"actor",lambda *a:True)
