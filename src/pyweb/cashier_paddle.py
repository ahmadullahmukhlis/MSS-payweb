"""Opt-in Paddle Billing API adapter; callers own account authorization."""
import hashlib
import hmac
import json
import re
import time
from collections.abc import Mapping
from .http_client import ServiceHttp

def _id(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"_[a-z0-9]{26}", value):
        raise ValueError("Invalid Paddle identifier")
    return value

class PaddleBilling:
    def __init__(self, secret, prices, *, sandbox=True, client=None):
        if type(sandbox) is not bool:
            raise TypeError("Expected sandbox boolean")
        if not isinstance(prices, Mapping) or not prices or len(prices) > 100:
            raise ValueError("Expected trusted price catalog")
        if any(not isinstance(name,str) or not name.strip() or len(name)>100 for name in prices):
            raise ValueError("Invalid price catalog name")
        self.prices = {name: _id(value, "pri") for name, value in prices.items()}
        self.transport = ServiceHttp("https://sandbox-api.paddle.com" if sandbox else "https://api.paddle.com", client=client)
        self.http = self.transport.with_token(secret)

    def close(self):
        self.transport.close()

    def _call(self, method, path, **kwargs):
        response = self.http.request(method, path, **kwargs)
        response.raise_for_status()
        envelope = response.json()
        if not isinstance(envelope,dict):
            raise ValueError("Invalid Paddle response envelope")
        result = envelope.get("data")
        if not isinstance(result, dict):
            raise ValueError("Invalid Paddle response")
        return result

    def checkout(self, customer, plan, *, quantity=1):
        customer = _id(customer, "ctm")
        if not isinstance(plan,str) or plan not in self.prices or type(quantity) is not int or not 1 <= quantity <= 100:
            raise ValueError("Invalid checkout items")
        result = self._call("POST", "/transactions", json={"customer_id": customer,
            "collection_mode": "automatic", "items": [{"price_id": self.prices[plan], "quantity": quantity}]})
        _id(result.get("id"), "txn")
        if result.get("customer_id") != customer:
            raise ValueError("Unexpected checkout customer")
        return result

    def subscription(self, customer, subscription):
        customer = _id(customer, "ctm")
        subscription = _id(subscription, "sub")
        result = self._call("GET", "/subscriptions/" + subscription)
        if result.get("id") != subscription or result.get("customer_id") != customer:
            raise PermissionError("Subscription ownership mismatch")
        return result

    def change(self, customer, subscription, action, *, immediately=False):
        if action not in ("cancel", "pause", "resume") or type(immediately) is not bool:
            raise ValueError("Invalid subscription action")
        if action == "resume" and not immediately:
            raise ValueError("Only immediate resume is supported")
        self.subscription(customer, subscription)
        result = self._call("POST", "/subscriptions/" + subscription + "/" + action,
                            json={"effective_from": "immediately" if immediately else "next_billing_period"})
        if result.get("id") != subscription or result.get("customer_id") != customer:
            raise ValueError("Unexpected subscription response")
        return result

def verify_webhook(body, signature, secret, *, now=None, tolerance=5):
    if not isinstance(body, bytes) or len(body) > 1048576 or not isinstance(signature, str) or len(signature) > 2048:
        raise ValueError("Invalid webhook envelope")
    if not isinstance(secret, bytes) or not secret or type(tolerance) is not int or not 1 <= tolerance <= 300:
        raise ValueError("Invalid webhook configuration")
    timestamps, hashes = [], []
    for part in signature.split(";"):
        key, sep, value = part.strip().partition("=")
        if not sep:
            raise ValueError("Invalid signature")
        if key == "ts":
            timestamps.append(value)
        elif key == "h1":
            hashes.append(value)
    if len(timestamps) != 1 or not re.fullmatch(r"[0-9]{1,12}", timestamps[0]) or not hashes or len(hashes) > 8:
        raise ValueError("Invalid signature")
    stamp = timestamps[0]
    from math import isfinite
    clock=time.time() if now is None else now
    if type(clock) not in (int,float) or not isfinite(clock) or clock<0:
        raise ValueError("Invalid webhook clock")
    if abs(clock - int(stamp)) > tolerance:
        raise ValueError("Expired signature")
    expected = hmac.new(secret, stamp.encode("ascii") + b":" + body, hashlib.sha256).hexdigest()
    if not any(re.fullmatch(r"[0-9a-f]{64}", value) and hmac.compare_digest(expected, value) for value in hashes):
        raise ValueError("Invalid signature")
    from .http_json_body_strict import decode_strict_json
    event=decode_strict_json(body,max_bytes=1048576)
    if not isinstance(event, dict) or not isinstance(event.get("event_type"), str) or not isinstance(event.get("data"), dict):
        raise ValueError("Invalid event")
    _id(event.get("event_id"), "evt")
    return event
