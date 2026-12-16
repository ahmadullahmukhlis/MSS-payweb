from pyweb.maintenance import Maintenance

def test_ambiguous_marker_fails_closed(tmp_path):
    maintenance=Maintenance(tmp_path)
    maintenance.down(30)
    maintenance.path.write_text('{"retry_after":30,"expires_at":9999999999,"expires_at":0}')
    assert maintenance.status()=={"active":True,"retry_after":60}
    maintenance.path.write_text('{"retry_after":30,"unexpected":true}')
    assert maintenance.status()=={"active":True,"retry_after":60}
    maintenance.down(30)
    assert maintenance.status()=={"active":True,"retry_after":30}
