from pyweb.http_client import ServiceHttp

def test_disable_retry_is_immutable():
    with ServiceHttp("https://example.com") as original:
        retrying=original.retry(attempts=3)
        single=retrying.without_retry()
        assert single._options.attempts==1
        assert retrying._options.attempts==3
        assert single.client is original.client
