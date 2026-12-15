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
