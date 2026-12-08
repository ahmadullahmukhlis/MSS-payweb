from pyweb.http_conditional_response_cache import conditional_json

def test_conditional():
    result=conditional_json({"id":1})
    assert result.status_code==200
    assert conditional_json({"id":1},result.headers["etag"]).status_code==304
    assert conditional_json({"id":2},result.headers["etag"]).status_code==200
    head=conditional_json({"id":1},head=True)
    assert head.body==b"" and head.headers["content-length"]==str(len(result.body))
