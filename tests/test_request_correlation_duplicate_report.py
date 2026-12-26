from pyweb.http_request_id_policy import request_correlation_collision_report

def test_collision_sources():
    rows=[{"request_id":"alpha","source":"trusted"},{"request_id":"alpha","source":"generated"},
          {"request_id":"beta","source":"trusted"},{"request_id":"beta","source":"trusted"}]
    report=request_correlation_collision_report(rows)
    assert report["total"]==4 and report["unique"]==2
    assert report["duplicates"]["alpha"]["sources"]=={"trusted":1,"generated":1}
    assert report["mixed_source_ids"]==("alpha",)
    assert request_correlation_collision_report([])["duplicates"]=={}
