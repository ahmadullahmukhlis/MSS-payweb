import pytest
from pyweb.http_content_disposition import *
P={"pdf":"application/pdf"};D=b"%PDF"
def test_policy():assert download_type_policy(P)==P
def test_type():assert download_type_for("a.pdf",P)=="application/pdf"
def test_require():
    with pytest.raises(ValueError):download_require_type("a.pdf","text/plain",P)
def test_digest():assert len(download_content_digest(D))==64
def test_verify():assert download_verify_content(D,download_content_digest(D))==D
def test_response():assert download_policy_response(D,"a.pdf",P).headers["cache-control"]=="no-store"
def test_verified():assert download_verified_response(D,"a.pdf",P,download_content_digest(D)).body==D
def test_auth():
    with pytest.raises(PermissionError):download_policy_authorized(D,"a.pdf",P,actor=None,authorize=lambda *_:True)
def test_manifest():assert download_policy_manifest(D,"a.pdf",P)["bytes"]==4
def test_changes():assert download_policy_changes(P,{"txt":"text/plain"})["removed"]==("pdf",)
