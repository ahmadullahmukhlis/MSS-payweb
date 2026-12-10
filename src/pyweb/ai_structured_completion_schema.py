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
