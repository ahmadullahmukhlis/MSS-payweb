"""Local backup alert evaluation and optional trusted application callback."""
import importlib
import json
import re
import sys
import time
from .cli_backup_monitor import health

def evaluate_alerts(report,*,max_recovery_age_hours=168,now=None):
    if type(max_recovery_age_hours) is not int or not 1<=max_recovery_age_hours<=8760:
        raise ValueError("Invalid recovery age threshold")
    now=time.time() if now is None else now
    alerts=[]
    def add(code,message):
        alerts.append({"severity":"warning","code":code,"message":message})
    age=report["latest_pair_age_hours"]
    if age is None:
        add("backup_missing","No complete private backup file pair found")
    elif age>report["max_age_hours"]:
        add("backup_stale","Latest backup file pair exceeds the age threshold")
    event=report["latest_recovery_event"]
    if event is None:
        add("recovery_missing","No recent local recovery event recorded")
    else:
        if event["status"]!="completed":
            add("recovery_failed","Latest recorded recovery operation failed")
        elapsed=(now-event["timestamp"])/3600
        if elapsed<0:
            add("recovery_clock","Recovery event timestamp is in the future")
        elif elapsed>max_recovery_age_hours:
            add("recovery_stale","Latest recovery event exceeds the age threshold")
    return {"status":"attention" if alerts else "no_alerts","alerts":alerts,"application_recovery_verified":False}

def load_handler(reference):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*:[A-Za-z_][A-Za-z0-9_]*",reference):
        raise ValueError("Expected trusted handler in module:function format")
    module,name=reference.split(":")
    handler=getattr(importlib.import_module(module),name,None)
    if not callable(handler):raise ValueError("Alert handler is not callable")
    return handler

def show_alerts(directory,history_directory,*,max_age_hours=24,max_recovery_age_hours=168,handler=None,as_json=False,stream=None,channels=(),attempts=3,outbox=None,cooldown_hours=24):
    stream=sys.stdout if stream is None else stream
    result=evaluate_alerts(health(directory,history_directory,max_age_hours=max_age_hours),max_recovery_age_hours=max_recovery_age_hours)
    if handler is not None and result["alerts"]:
        # Send only fixed diagnostic codes/messages, no paths, URLs or credentials.
        try:load_handler(handler)([dict(alert) for alert in result["alerts"]])
        except Exception:raise ValueError("Backup alert handler failed") from None
    if channels:
        if outbox is not None:
            from .cli_backup_outbox import enqueue
            result["delivery"]=enqueue(outbox,result["alerts"],channels,cooldown_hours=cooldown_hours)
        else:
            from .cli_backup_delivery import deliver_alerts
            result["delivery"]=deliver_alerts(result["alerts"],channels,attempts=attempts)
    if as_json:print(json.dumps(result),file=stream)
    else:
        print("MSS PayWeb · Backup alerts",file=stream)
        for alert in result["alerts"]:
            print("WARNING  "+alert["code"]+"  "+alert["message"],file=stream)
        if not result["alerts"]:print("No local alert conditions detected",file=stream)
        for delivery in result.get("delivery",[]):print("Delivery "+delivery["channel"]+": "+delivery["status"],file=stream)
        print("Local metadata only; independent recovery validation required.",file=stream)
    return int(bool(result["alerts"]))
