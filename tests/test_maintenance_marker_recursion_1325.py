from pyweb.maintenance import Maintenance

def test_nested_invalid_marker_fails_closed(tmp_path):
    maintenance=Maintenance(tmp_path)
    maintenance.down()
    maintenance.path.write_text("["*1500+"0"+"]"*1500)
    assert maintenance.status()=={"active":True,"retry_after":60}
