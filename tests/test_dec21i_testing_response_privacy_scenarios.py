import httpx
from pyweb.testing_response_privacy_inventory import privacy_markers, privacy_response_sizes, privacy_status_histogram, privacy_require_no_store, privacy_assert_sensitive_batch, privacy_assert_headers_absent, privacy_report_batch, privacy_assert_no_redirect_secrets, privacy_assert_response_budget, privacy_test_callback

def test_privacy_markers():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_markers(['secret'])==('secret',)


def test_privacy_response_sizes():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_response_sizes(rows)==(2,)


def test_privacy_status_histogram():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_status_histogram(rows)=={200:1}


def test_privacy_require_no_store():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_require_no_store(rows)==tuple(rows)


def test_privacy_assert_sensitive_batch():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_assert_sensitive_batch(rows,['secret'])==1


def test_privacy_assert_headers_absent():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_assert_headers_absent(rows,['authorization'])==1


def test_privacy_report_batch():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_report_batch(rows,['secret'])['safe']==1


def test_privacy_assert_no_redirect_secrets():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_assert_no_redirect_secrets(rows,['secret'])==1


def test_privacy_assert_response_budget():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_assert_response_budget(rows,max_total=2)==2


def test_privacy_test_callback():
    rows=[httpx.Response(200,content=b'ok',headers={'cache-control':'no-store'})]
    assert privacy_test_callback(['secret'])(rows)==1
