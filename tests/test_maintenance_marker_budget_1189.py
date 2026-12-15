from pyweb.maintenance import Maintenance

def test_oversized_marker_fails_closed(tmp_path):
    maintenance=Maintenance(tmp_path)
    maintenance.down(12)
    assert maintenance.status()=={"active":True,"retry_after":12}
    maintenance.path.write_bytes(b" "*5000+b'{"retry_after":1}')
    assert maintenance.status()=={"active":True,"retry_after":60}
    maintenance.up()
    assert maintenance.status()=={"active":False}
