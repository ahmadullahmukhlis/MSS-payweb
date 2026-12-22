import pytest
from pyweb.ai_retrieval_document_diversity import *
R=[{"id":"a","document":"d","source":"s","score":.8,"text":"a"},{"id":"b","document":"e","source":"s","score":.7,"text":"b"},{"id":"c","document":"f","source":"t","score":.6,"text":"c"}]
P=source_quota_policy({})
def test_policy():assert P["default"]==1
def test_inventory():assert len(source_hit_inventory(R))==3
def test_hits():assert tuple(r["id"] for r in source_quota_hits(R,P))==("a","c")
def test_counts():assert source_counts(R)=={"s":2,"t":1}
def test_report():assert source_quota_report(R,P)["sources"]=={"s":1,"t":1}
def test_coverage():
    with pytest.raises(LookupError):source_require_coverage(R,P,3)
def test_auth():assert len(source_quota_authorized(R,P,actor=1,authorize=lambda a,s,i:s=="t"))==1
def test_remaining():assert source_quota_remaining(R,P)=={"s":0,"t":0}
def test_violations():assert source_quota_violations(R,P)=={"s":2}
def test_context():assert source_quota_context(R,P,max_bytes=1)["bytes"]==1
