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

def summary_ids(page):
    return tuple(row["id"] for row in page["data"])

def summary_total(page):
    return sum(row["aggregated_value"] for row in page["data"])

def summary_bounds(page):
    rows=page["data"]
    return (min(r["start_time"] for r in rows),max(r["end_time"] for r in rows)) if rows else None

def iter_summary_pages(billing,principal,customer,name,*,start,end,group=None,limit=20,after=None,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
    seen=set()
    for _ in range(max_pages):
        page=billing.summaries(principal,customer,name,start=start,end=end,group=group,limit=limit,after=after)
        ids=summary_ids(page)
        if len(ids)!=len(set(ids)) or set(ids)&seen:raise BillingError("Duplicate summary across pages")
        seen.update(ids)
        cursor=page["next_after"]
        if cursor is not None and (not ids or cursor!=ids[-1] or cursor==after):raise BillingError("Invalid summary cursor")
        yield page
        if cursor is None:return
        after=cursor

def collect_summaries(billing,principal,customer,name,**options):
    result={"data":[],"next_after":None}
    for page in iter_summary_pages(billing,principal,customer,name,**options):
        result["data"].extend(page["data"]);result["next_after"]=page["next_after"]
    return result

def summary_report(page):
    return {"count":len(page["data"]),"total":summary_total(page),"bounds":summary_bounds(page),"complete":page["next_after"] is None}

def require_complete_summaries(page):
    if page["next_after"] is not None:raise ValueError("Summary page budget exhausted")
    return page

def meter_summary_report(billing,principal,customer,name,**options):
    page=collect_summaries(billing,principal,customer,name,**options)
    return {"page":page,"report":summary_report(page)}

def require_nonoverlap(page):
    rows=sorted(page["data"],key=lambda r:(r["start_time"],r["end_time"]))
    if any(a["end_time"]>b["start_time"] for a,b in zip(rows,rows[1:])):raise ValueError("Overlapping summary intervals")
    return page

def reconcile_summary_total(page,expected):
    if type(expected) is not int:raise ValueError("Integer expected usage required")
    require_nonoverlap(require_complete_summaries(page))
    actual=summary_total(page)
    return {"expected":expected,"actual":actual,"difference":actual-expected,"matches":actual==expected}



def summary_coverage(page,*,start,end):
    """Distinguish observed usage from unreported time intervals.

    Missing intervals are not implicitly treated as zero usage.
    """
    if type(start) is not int or type(end) is not int or not 0<=start<end or end-start>366*86400:
        raise ValueError("Invalid coverage interval")
    if not isinstance(page,dict) or set(page)!={"data","next_after"} or page["next_after"] is not None:
        raise ValueError("Complete summary inventory required")
    rows=page["data"]
    if not isinstance(rows,(list,tuple)) or len(rows)>10000:
        raise ValueError("Invalid summary inventory")
    intervals=[]
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","start_time","end_time","aggregated_value"}:
            raise ValueError("Invalid usage summary")
        rid,a,b,value=(row[k] for k in ("id","start_time","end_time","aggregated_value"))
        if (not isinstance(rid,str) or not re.fullmatch(r"mtrusg_[A-Za-z0-9_]{1,512}",rid)
                or rid in seen or type(a) is not int or type(b) is not int or not start<=a<b<=end
                or type(value) is not int or abs(value)>2**63-1):
            raise ValueError("Invalid usage summary")
        seen.add(rid)
        intervals.append((a,b,value))
    cursor=start
    gaps=[]
    observed=0
    for a,b,value in sorted(intervals):
        if a<cursor:raise ValueError("Overlapping usage intervals")
        if a>cursor:gaps.append((cursor,a))
        observed+=value
        cursor=b
    if cursor<end:gaps.append((cursor,end))
    missing=sum(b-a for a,b in gaps)
    return {"observed_total":observed,"covered_seconds":end-start-missing,
            "missing_seconds":missing,"gaps":tuple(gaps),"complete_coverage":not gaps}

def meter_coverage_report(billing,principal,customer,name,*,start,end,**options):
    page=collect_summaries(billing,principal,customer,name,start=start,end=end,**options)
    return summary_coverage(page,start=start,end=end)
