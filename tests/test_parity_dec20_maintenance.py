import pytest
from pyweb.maintenance import Maintenance

def test_maintenance_clock(tmp_path):
    m=Maintenance(tmp_path)
    m.path.parent.mkdir(parents=True)
    m.path.write_text('{"retry_after":60,"expires_at":1000}')
    assert m.status(now=995)=={"active":True,"retry_after":5}
    assert m.status(now=1000)=={"active":False}
    with pytest.raises(ValueError):
        m.status(now=float("nan"))
