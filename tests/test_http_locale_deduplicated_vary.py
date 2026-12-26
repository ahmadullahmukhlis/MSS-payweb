from pyweb.http_locale_context import locale_response_headers

def test_deduplication():
    headers=[(b"vary",b"Accept-Encoding, accept-language"),(b"Vary",b"ACCEPT-ENCODING, Cookie"),(b"content-language",b"ps")]
    rows=locale_response_headers(headers,"en")
    assert [v for k,v in rows if k==b"vary"]==[b"Accept-Encoding, accept-language, Cookie"]
    assert (b"content-language",b"ps") in rows
    assert locale_response_headers([(b"vary",b"*, Cookie")],"en")[-1]==(b"vary",b"*")
