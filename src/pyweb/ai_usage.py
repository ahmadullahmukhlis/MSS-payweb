"""Metadata-preserving completion response adapter."""
from dataclasses import dataclass
from .ai import OpenAICompatible
@dataclass(frozen=True)
class CompletionResult:
    text:str
    model:str
    input_tokens:int
    output_tokens:int
    total_tokens:int

def complete_with_usage(provider,messages,*,max_tokens=1024):
    if not isinstance(provider,OpenAICompatible):raise TypeError("Compatible provider required")
    if type(max_tokens) is not int or not 1<=max_tokens<=8192:raise ValueError("Invalid output budget")
    if not isinstance(messages,list) or not 1<=len(messages)<=64 or any(not isinstance(m,dict) or set(m)!={"role","content"} or m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) for m in messages) or sum(len(m["content"].encode()) for m in messages)>65536:raise ValueError("Invalid messages")
    row=provider._post("/chat/completions",{"model":provider.model,"messages":messages,"n":1,"max_tokens":max_tokens})
    if not isinstance(row,dict):raise ValueError("Invalid response")
    choices,usage,model=row.get("choices"),row.get("usage"),row.get("model")
    if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict) or choices[0].get("finish_reason")!="stop" or not isinstance(usage,dict) or not isinstance(model,str) or not 1<=len(model)<=128:raise ValueError("Incomplete response")
    message=choices[0].get("message")
    if not isinstance(message,dict) or message.get("refusal") or not isinstance(message.get("content"),str) or len(message["content"].encode())>262144:raise ValueError("Invalid message")
    values=[usage.get(k) for k in ("prompt_tokens","completion_tokens","total_tokens")]
    if any(type(v) is not int or not 0<=v<=10**9 for v in values) or values[0]+values[1]!=values[2]:raise ValueError("Invalid usage")
    return CompletionResult(message["content"],model,*values)
