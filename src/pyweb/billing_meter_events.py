"""Stripe meter events with trusted meter configuration and explicit billing policy."""
import re
import time
import hashlib
import json
from .billing_advanced import StripeBilling,BillingError,identifier,positive

class MeterBilling(StripeBilling):
    def __init__(self,*args,meters,**kwargs):
        super().__init__(*args,**kwargs)
        self.meters=dict(meters)
        if not 1<=len(self.meters)<=100 or any(not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",name) for name in self.meters):
            raise ValueError("Invalid meter catalog")
        for meter in self.meters.values():identifier(meter,"mtr")

    def _meter(self,name):
        if name not in self.meters:raise ValueError("Meter not approved")
        identity=self.meters[name]
        row=self._call("GET","/billing/meters/"+identity)
        mapping=row.get("customer_mapping")
        settings=row.get("value_settings")
        event=row.get("event_name")
        if (row.get("id")!=identity or row.get("status")!="active" or
            not isinstance(event,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",event) or
            not isinstance(mapping,dict) or mapping.get("type")!="by_id" or mapping.get("event_payload_key")!="stripe_customer_id" or
            not isinstance(settings,dict) or settings.get("event_payload_key")!="value"):
            raise BillingError("Unsupported or inactive meter configuration")
        return identity,event

    def report(self,principal,customer,name,quantity,*,timestamp,event_id):
        self._permit(principal,customer,"meter:report:"+name)
        positive(quantity,1000000000)
        now=int(time.time())
        if type(timestamp) is not int or not now-35*86400<=timestamp<=now+300:
            raise ValueError("Usage timestamp outside reporting window")
        if not isinstance(event_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",event_id):
            raise ValueError("Stable usage event ID required")
        identity,event=self._meter(name)
        stable=hashlib.sha256(json.dumps([customer,identity,event_id],separators=(",",":")).encode()).hexdigest()
        data={"event_name":event,"payload[stripe_customer_id]":customer,"payload[value]":str(quantity),
            "identifier":stable,"timestamp":timestamp}
        row=self._call("POST","/billing/meter_events",data=data,key=stable)
        if (row.get("object")!="billing.meter_event" or row.get("identifier")!=stable or
            row.get("event_name")!=event or row.get("timestamp")!=timestamp or
            row.get("payload")!={"stripe_customer_id":customer,"value":str(quantity)}):
            raise BillingError("Unexpected meter event response")
        return {"identifier":stable,"accepted":True,"timestamp":timestamp}

    def summaries(self,principal,customer,name,*,start,end,group=None,limit=20,after=None):
        self._permit(principal,customer,"meter:read:"+name)
        if group not in (None,"hour","day"):raise ValueError("Invalid grouping")
        boundary={None:60,"hour":3600,"day":86400}[group]
        if (type(start) is not int or type(end) is not int or not 0<=start<end<=int(time.time()) or
            end-start>366*86400 or start%boundary or end%boundary):raise ValueError("Invalid summary interval")
        positive(limit,100)
        identity,_=self._meter(name)
        params={"customer":customer,"start_time":start,"end_time":end,"limit":limit}
        if group:params["value_grouping_window"]=group
        # Summary IDs can be longer than ordinary Stripe resource IDs.
        def cursor(value):
            if not isinstance(value,str) or not re.fullmatch(r"mtrusg_[A-Za-z0-9_]{1,512}",value):raise ValueError("Invalid summary cursor")
            return value
        if after is not None:params["starting_after"]=cursor(after)
        response=self._call("GET","/billing/meters/"+identity+"/event_summaries",params=params)
        rows,more=response.get("data"),response.get("has_more")
        if not isinstance(rows,list) or len(rows)>limit or type(more) is not bool or (more and not rows):
            raise BillingError("Invalid summary page")
        data=[];seen=set()
        for row in rows:
            if not isinstance(row,dict):raise BillingError("Invalid summary")
            rid=cursor(row.get("id"))
            a,b,value=row.get("start_time"),row.get("end_time"),row.get("aggregated_value")
            if (rid in seen or rid==after or row.get("meter")!=identity or
                type(a) is not int or type(b) is not int or not start<=a<b<=end or
                type(value) is not int or abs(value)>2**63-1):
                raise BillingError("Unexpected summary")
            seen.add(rid)
            data.append({"id":rid,"start_time":a,"end_time":b,"aggregated_value":value})
        return {"data":data,"next_after":data[-1]["id"] if more else None}
