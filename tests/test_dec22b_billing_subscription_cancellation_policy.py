import pytest
from types import SimpleNamespace as N
from contextlib import nullcontext
from pyweb.billing_subscription_cancellation_policy import *
class DB:
    def transaction(self):return nullcontext(self)
    def get(self,*_):return N(customer="c",status="active")
A=N(db=DB(),current_user=lambda:{"id":1});O={"customer_for":lambda _: "c","authorize":lambda *_:True}
def review():return cancellation_review(A,1,"a",**O)
def test_policy():assert cancellation_policy_document(["active"])["eligible_statuses"]==("active",)
def test_digest():assert len(cancellation_preview_digest(review()["preview"]))==64
def test_review():assert review()["preview"]["eligible"]
def test_confirm():assert cancellation_review_confirm(A,1,"a",review()["digest"],**O)["id"]=="a"
def test_batch():assert tuple(cancellation_review_batch(A,1,["a"],**O))==("a",)
def test_summary():assert cancellation_review_summary({"a":review()})["eligible"]==("a",)
def test_changes():assert cancellation_review_changes({"a":review()},{"a":review()})=={}
def test_compare():assert cancellation_status_compare("active","canceled")["cancelled"]
def test_response():assert cancellation_review_response(review()).headers["cache-control"]=="no-store"
def test_router():assert len(cancellation_preview_router(A,**O).routes)==1
