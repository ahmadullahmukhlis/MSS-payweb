import json
from threading import Lock

class BudgetExceeded(RuntimeError):pass

class BudgetedProvider:
    def __init__(self,provider,*,max_calls=5,max_input_bytes=65536,max_output_bytes=32768):
        limits=(max_calls,max_input_bytes,max_output_bytes)
        if any(type(n) is not int or n<1 for n in limits):raise ValueError("Invalid budget")
        self.provider=provider
        self.max_calls,self.max_input_bytes,self.max_output_bytes=limits
        self.calls=self.input_bytes=self.output_bytes=0
        self.lock=Lock()
    def complete(self,messages):
        size=len(json.dumps(messages,ensure_ascii=False,allow_nan=False).encode())
        with self.lock:
            if self.calls>=self.max_calls or self.input_bytes+size>self.max_input_bytes or self.output_bytes>=self.max_output_bytes:raise BudgetExceeded("Provider budget exceeded")
            self.calls+=1
            self.input_bytes+=size
            result=self.provider.complete(messages)
            if not isinstance(result,str):raise TypeError("Provider must return text")
            self.output_bytes+=len(result.encode())
            if self.output_bytes>self.max_output_bytes:raise BudgetExceeded("Output budget exceeded")
            return result

def provider_budget_snapshot(provider):
    if not isinstance(provider,BudgetedProvider): raise TypeError("Expected budgeted provider")
    with provider.lock: return {"calls":provider.calls,"input_bytes":provider.input_bytes,"output_bytes":provider.output_bytes,"max_calls":provider.max_calls,"max_input_bytes":provider.max_input_bytes,"max_output_bytes":provider.max_output_bytes}

def provider_budget_remaining(provider):
    row=provider_budget_snapshot(provider)
    return {k:max(0,row["max_"+k]-row[k]) for k in ("calls","input_bytes","output_bytes")}

def provider_message_bytes(messages):
    return len(json.dumps(messages,ensure_ascii=False,allow_nan=False).encode("utf-8"))

def provider_budget_can_complete(provider,messages):
    row=provider_budget_remaining(provider)
    return row["calls"]>0 and row["output_bytes"]>0 and provider_message_bytes(messages)<=row["input_bytes"]

def provider_budget_require(provider,messages):
    if not provider_budget_can_complete(provider,messages): raise BudgetExceeded("Provider budget exceeded")
    return provider_budget_remaining(provider)

def provider_complete_checked(provider,messages,*,maximum_input=65536):
    if type(maximum_input) is not int or not 1<=maximum_input<=1048576: raise ValueError("Invalid input budget")
    size=provider_message_bytes(messages)
    if size>maximum_input: raise BudgetExceeded("Request input budget exceeded")
    return provider.complete(messages)

def provider_complete_authorized(provider,messages,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor) is not True: raise PermissionError("Provider denied")
    return provider_complete_checked(provider,messages,**options)

def provider_batch_preflight(provider,batches,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100: raise ValueError("Invalid batch")
    rows=tuple(islice(batches,maximum+1));remaining=provider_budget_remaining(provider)
    if len(rows)>maximum or len(rows)>remaining["calls"] or sum(provider_message_bytes(v) for v in rows)>remaining["input_bytes"] or remaining["output_bytes"]<1: raise BudgetExceeded("Batch budget exceeded")
    return rows

def provider_complete_batch(provider,batches,*,maximum=100):
    rows=provider_batch_preflight(provider,batches,maximum=maximum)
    return tuple(provider.complete(v) for v in rows)

def provider_budget_report(provider):
    row=provider_budget_snapshot(provider)
    remaining={k:max(0,row["max_"+k]-row[k]) for k in ("calls","input_bytes","output_bytes")}
    return {"usage":row,"remaining":remaining,"exhausted":any(v==0 for v in remaining.values())}
