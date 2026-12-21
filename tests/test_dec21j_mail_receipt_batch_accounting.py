from datetime import datetime,timezone
from pyweb.mail_delivery_receipt import DeliveryReceipt

from pyweb.mail_delivery_receipt import receipt_inventory, receipt_outcomes, receipt_totals, receipt_acceptance_ratio, receipt_group_by_message, receipt_merge_retries, receipt_retry_plan, receipt_public_report, receipt_incomplete_ids, require_receipt_batch_complete

def test_receipt_inventory():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_inventory([receipt])==(receipt,)


def test_receipt_outcomes():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_outcomes([receipt])=={'partial':1}


def test_receipt_totals():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_totals([receipt])=={'messages':1,'accepted':1,'refused':1}


def test_receipt_acceptance_ratio():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_acceptance_ratio([receipt])==0.5


def test_receipt_group_by_message():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_group_by_message([receipt])=={'m':(receipt,)}


def test_receipt_merge_retries():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_merge_retries([receipt])=={'m':receipt}


def test_receipt_retry_plan():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_retry_plan([receipt])=={'m':('b',)}


def test_receipt_public_report():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_public_report([receipt])['outcomes']=={'partial':1}


def test_receipt_incomplete_ids():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert receipt_incomplete_ids([receipt])==('m',)


def test_require_receipt_batch_complete():
    receipt=DeliveryReceipt('m',('a',),('b',),datetime.now(timezone.utc))
    assert require_receipt_batch_complete([])=={}
