from pyweb.http_security_headers import *
def test_nosniff():assert nosniff()["X-Content-Type-Options"]=="nosniff"
def test_frame():assert frame_options()["X-Frame-Options"]=="DENY"
def test_referrer():assert referrer_policy()["Referrer-Policy"]=="no-referrer"
def test_hsts():assert hsts(30,True)["Strict-Transport-Security"]=="max-age=30; includeSubDomains"
def test_opener():assert cross_origin_opener()["Cross-Origin-Opener-Policy"]=="same-origin"
def test_resource():assert cross_origin_resource()["Cross-Origin-Resource-Policy"]=="same-origin"
def test_embedder():assert cross_origin_embedder()["Cross-Origin-Embedder-Policy"]=="require-corp"
def test_permissions():assert permissions_deny("camera")["Permissions-Policy"]=="camera=()"
def test_csp():assert csp({"default-src":["'none'"]})["Content-Security-Policy"]=="default-src 'none'"
def test_index():assert no_index()["X-Robots-Tag"]=="noindex, nofollow"
def test_cache():assert no_download_cache()["Cache-Control"]=="no-store"
def test_merge():assert len(merge_headers(nosniff(),frame_options()))==2
