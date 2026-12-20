from pyweb.notification_coalescing_plan import coalesced_records

def test_coalesced_records():
    rows=[{"recipient":"a","topic":"news","message":"old"},{"recipient":"a","topic":"news","message":"new"}]
    assert coalesced_records(rows)[0]["record"]["message"]=="new"
    assert coalesced_records(rows,keep="first")[0]["record"]["message"]=="old"
    assert coalesced_records(rows)[0]["count"]==2
