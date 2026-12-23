"""Opt-in strict JSON-schema output for compatible chat providers."""
import json
import math
from pydantic import BaseModel,ValidationError
from .ai import OpenAICompatible
def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("Duplicate output key")
        result[key]=value
    return result
def _nonfinite(value):raise ValueError("Nonfinite JSON")
def _finite_float(value):
    number=float(value)
    if not math.isfinite(number):raise ValueError("Nonfinite JSON")
    return number
class StructuredProvider(OpenAICompatible):
    def generate(self,messages,schema,*,max_tokens=1024,max_bytes=65536):
        if not isinstance(schema,type) or not issubclass(schema,BaseModel):raise TypeError("Pydantic output schema required")
        if schema.model_config.get("extra")!="forbid":raise ValueError("Output model must forbid extra fields")
        if type(max_tokens) is not int or not 1<=max_tokens<=8192 or type(max_bytes) is not int or not 1<=max_bytes<=262144:raise ValueError("Invalid output limits")
        if not isinstance(messages,list) or not 1<=len(messages)<=64 or any(not isinstance(m,dict) or set(m)!={"role","content"} or m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) for m in messages):raise ValueError("Invalid messages")
        if sum(len(m["content"].encode()) for m in messages)>65536:raise ValueError("Input too large")
        specification=schema.model_json_schema()
        if len(json.dumps(specification,allow_nan=False).encode())>65536:raise ValueError("Schema too large")
        result=self._post("/chat/completions",{"model":self.model,"messages":messages,"n":1,"max_tokens":max_tokens,
            "response_format":{"type":"json_schema","json_schema":{"name":"structured_output","strict":True,"schema":specification}}})
        if not isinstance(result,dict):raise ValueError("Invalid provider response")
        choices=result.get("choices")
        if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict) or choices[0].get("finish_reason")!="stop":raise ValueError("Incomplete structured output")
        message=choices[0].get("message",{})
        if not isinstance(message,dict):raise ValueError("Invalid provider message")
        raw=message.get("content")
        if message.get("refusal") or not isinstance(raw,str) or len(raw.encode())>max_bytes:raise ValueError("Structured output unavailable")
        try:value=json.loads(raw,object_pairs_hook=_unique,parse_constant=_nonfinite,parse_float=_finite_float)
        except RecursionError:raise ValueError("Structured output nesting exceeds limit") from None
        try:return schema.model_validate(value,strict=True)
        except ValidationError:raise ValueError("Structured output failed validation") from None

from itertools import islice

def structured_limits(*,max_bytes=65536,max_depth=32,max_nodes=10000):
    if any(type(v) is not int or not 1<=v<=limit for v,limit in ((max_bytes,262144),(max_depth,128),(max_nodes,100000))): raise ValueError("Invalid structured output limits")
    return max_bytes,max_depth,max_nodes

def structured_schema(schema):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or schema.model_config.get("extra")!="forbid": raise TypeError("Closed Pydantic model required")
    return schema

def structured_document(raw,*,max_bytes=65536,max_depth=32,max_nodes=10000):
    structured_limits(max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes)
    if not isinstance(raw,str) or len(raw.encode("utf-8"))>max_bytes: raise ValueError("Invalid output bytes")
    try: value=json.loads(raw,object_pairs_hook=_unique,parse_constant=_nonfinite,parse_float=_finite_float)
    except RecursionError: raise ValueError("Output exceeds nesting limit") from None
    stack=[(value,0)];count=0
    while stack:
        node,depth=stack.pop();count+=1
        if count>max_nodes or depth>max_depth: raise ValueError("Output exceeds structure limits")
        if isinstance(node,dict): stack.extend((v,depth+1) for v in node.values())
        elif isinstance(node,list): stack.extend((v,depth+1) for v in node)
    return value

def structured_parse(raw,schema,**limits):
    schema=structured_schema(schema)
    value=structured_document(raw,**limits)
    try: return schema.model_validate(value,strict=True)
    except ValidationError: raise ValueError("Structured output failed validation") from None

def structured_response_text(response):
    if not isinstance(response,dict): raise ValueError("Invalid response")
    choices=response.get("choices")
    if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict) or choices[0].get("finish_reason")!="stop": raise ValueError("Incomplete response")
    message=choices[0].get("message")
    if not isinstance(message,dict) or message.get("refusal") or message.get("tool_calls") or not isinstance(message.get("content"),str): raise ValueError("Output unavailable")
    return message["content"]

def structured_parse_response(response,schema,**limits):
    return structured_parse(structured_response_text(response),schema,**limits)

def structured_parse_batch(outputs,schema,*,maximum=100,**limits):
    structured_schema(schema)
    if isinstance(outputs,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid output batch")
    rows=tuple(islice(outputs,maximum+1))
    if len(rows)>maximum: raise ValueError("Output batch exceeds budget")
    return tuple(structured_parse(raw,schema,**limits) for raw in rows)

def structured_export(value,schema,**limits):
    schema=structured_schema(schema)
    if not isinstance(value,schema): raise TypeError("Unexpected output model")
    raw=value.model_dump_json()
    return structured_parse(raw,schema,**limits).model_dump(mode="json")

def structured_output_contract(schema,*,max_bytes=65536):
    schema=structured_schema(schema)
    if type(max_bytes) is not int or not 1<=max_bytes<=262144: raise ValueError("Invalid schema budget")
    value=schema.model_json_schema()
    raw=json.dumps(value,allow_nan=False,ensure_ascii=False,separators=(",",":"))
    if len(raw.encode())>max_bytes: raise ValueError("Schema exceeds budget")
    return value

def structured_generate_checked(provider,messages,schema,*,max_tokens=1024,max_bytes=65536,max_depth=32,max_nodes=10000):
    if not isinstance(provider,StructuredProvider): raise TypeError("Structured provider required")
    structured_schema(schema);structured_limits(max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes)
    value=provider.generate(messages,schema,max_tokens=max_tokens,max_bytes=max_bytes)
    return structured_parse(value.model_dump_json(),schema,max_bytes=max_bytes,max_depth=max_depth,max_nodes=max_nodes)
