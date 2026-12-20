import json
from pydantic import BaseModel,ValidationError
def complete_structured(provider,messages,schema,*,max_bytes=65536):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or schema.model_config.get("extra")!="forbid":raise TypeError("Strict named schema required")
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte limit")
    raw=provider.complete([{"role":"system","content":"Return only JSON matching this schema: "+json.dumps(schema.model_json_schema(),ensure_ascii=True)},*messages])
    if not isinstance(raw,str) or len(raw.encode())>max_bytes:raise ValueError("Invalid model response")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate field")
            result[k]=v
        return result
    def reject(value):raise ValueError("Nonfinite number")
    try:return schema.model_validate(json.loads(raw,object_pairs_hook=pairs,parse_constant=reject),strict=True)
    except (ValidationError,ValueError,RecursionError):raise ValueError("Invalid structured completion") from None

def validate_schema(schema):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or schema.model_config.get("extra")!="forbid" or getattr(schema,"__pydantic_root_model__",False):raise TypeError("Strict named schema required")
    return schema

def schema_bytes(schema,*,max_bytes=32768):
    if type(max_bytes) is not int or not 1<=max_bytes<=262144:raise ValueError("Invalid schema budget")
    raw=json.dumps(validate_schema(schema).model_json_schema(),ensure_ascii=True,allow_nan=False).encode()
    if len(raw)>max_bytes:raise ValueError("Schema exceeds budget")
    return raw

def decode_object(raw,*,max_bytes=65536):
    import math
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or not isinstance(raw,str) or len(raw.encode())>max_bytes:raise ValueError("Invalid response")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate field")
            result[k]=v
        return result
    def finite(value):
        number=float(value)
        if not math.isfinite(number):raise ValueError("Nonfinite number")
        return number
    def reject(value):raise ValueError("Nonfinite number")
    data=json.loads(raw,object_pairs_hook=pairs,parse_constant=reject,parse_float=finite)
    if not isinstance(data,dict):raise ValueError("Object required")
    json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
    return data

def decode_structured(raw,schema,**limits):
    validate_schema(schema)
    return schema.model_validate(decode_object(raw,**limits),strict=True)

def encode_structured(record,*,max_bytes=65536):
    if not isinstance(record,BaseModel):raise TypeError("Model required")
    raw=json.dumps(record.model_dump(mode="json"),allow_nan=False,ensure_ascii=False)
    decode_object(raw,max_bytes=max_bytes)
    return raw

def schema_message(schema,*,max_bytes=32768):
    return {"role":"system","content":"Return only JSON matching this schema: "+schema_bytes(schema,max_bytes=max_bytes).decode()}

def prepare_messages(schema,messages,*,max_schema_bytes=32768,max_input_bytes=131072):
    if not isinstance(messages,(list,tuple)) or not 1<=len(messages)<=100 or type(max_input_bytes) is not int or not 1<=max_input_bytes<=1048576:raise ValueError("Invalid messages")
    rows=[schema_message(schema,max_bytes=max_schema_bytes)]
    for row in messages:
        if not isinstance(row,dict) or set(row)!={"role","content"} or row["role"] not in ("user","assistant") or not isinstance(row["content"],str):raise ValueError("Invalid message")
        rows.append(dict(row))
    if len(json.dumps(rows,ensure_ascii=False).encode())>max_input_bytes:raise ValueError("Input exceeds budget")
    return rows

def complete_checked(provider,messages,schema,*,max_bytes=65536,max_schema_bytes=32768,max_input_bytes=131072):
    rows=prepare_messages(schema,messages,max_schema_bytes=max_schema_bytes,max_input_bytes=max_input_bytes)
    return decode_structured(provider.complete(rows),schema,max_bytes=max_bytes)

def completion_report(raw,schema,**limits):
    result=decode_structured(raw,schema,**limits)
    return {"bytes":len(raw.encode()),"fields":tuple(sorted(result.model_fields_set))}

def decode_batch(responses,schema,*,max_items=100,max_bytes=65536):
    from itertools import islice
    if isinstance(responses,str) or type(max_items) is not int or not 1<=max_items<=1000:raise ValueError("Invalid batch")
    rows=tuple(islice(responses,max_items+1))
    if len(rows)>max_items:raise ValueError("Too many responses")
    return tuple(decode_structured(r,schema,max_bytes=max_bytes) for r in rows)
