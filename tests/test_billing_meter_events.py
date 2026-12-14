import time
from urllib.parse import parse_qs
import httpx,pytest
from pyweb.billing_meter_events import MeterBilling
from pyweb.billing_advanced import BillingError

def test_usage_reporting_and_customer_scoped_summary():
    calls=[];now=int(time.time());end=now-now%3600;start=end-3600
    def handler(req):
        calls.append(req)
        if req.url.path.endswith("/mtr_demo"):
            return httpx.Response(200,json={"id":"mtr_demo","status":"active","event_name":"api_calls","customer_mapping":{"type":"by_id","event_payload_key":"stripe_customer_id"},"value_settings":{"event_payload_key":"value"}})
        if req.method=="POST":
            data=parse_qs(req.content.decode())
            assert req.headers["idempotency-key"]==data["identifier"][0]
            assert data["payload[stripe_customer_id]"]==["cus_demo"]
            return httpx.Response(200,json={"object":"billing.meter_event","identifier":data["identifier"][0],"event_name":"api_calls","timestamp":now,"payload":{"stripe_customer_id":"cus_demo","value":"25"}})
        assert req.url.params["customer"]=="cus_demo"
        return httpx.Response(200,json={"data":[{"id":"mtrusg_demo","meter":"mtr_demo","start_time":start,"end_time":end,"aggregated_value":25}],"has_more":False})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        billing=MeterBilling("test",lambda p,c,a:p==1,meters={"calls":"mtr_demo"},success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        first=billing.report(1,"cus_demo","calls",25,timestamp=now,event_id="request-1")
        second=billing.report(1,"cus_demo","calls",25,timestamp=now,event_id="request-1")
        assert first==second and first["accepted"]
        assert billing.summaries(1,"cus_demo","calls",start=start,end=end,group="hour")["data"][0]["aggregated_value"]==25
        before=len(calls)
        with pytest.raises(PermissionError):billing.report(2,"cus_demo","calls",25,timestamp=now,event_id="denied")
        with pytest.raises(ValueError):billing.report(1,"cus_demo","calls",True,timestamp=now,event_id="invalid")
        assert len(calls)==before
