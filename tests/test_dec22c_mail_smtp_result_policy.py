import pytest
from datetime import datetime,timezone
from pyweb.mail_smtp_result_policy import *
R={"a":(250,"2.0.0"),"b":(450,"4.2.0")}
def test_status():
    with pytest.raises(ValueError):enhanced_status(450,"5.2.0")
def test_response():assert enhanced_response(250,"2.0.0")["enhanced"]==(2,0,0)
def test_inventory():assert enhanced_inventory(R)["b"]["code"]==450
def test_subjects():assert enhanced_subject_counts(R)=={0:1,2:1}
def test_retry():assert enhanced_retryable(R)==("b",)
def test_retry_report():assert enhanced_retry_report(R,attempt=1,denied_subjects=[2])["blocked"]==("b",)
def test_merge():assert enhanced_merge_retry(R,{"b":(250,"2.0.0")})["b"][0]==250
def test_public():assert enhanced_public_report(R)["counts"]["accepted"]==1
def test_final():assert enhanced_require_final(R)["a"]==250
def test_receipt():assert enhanced_delivery_receipt("m",R,datetime.now(timezone.utc)).partial
