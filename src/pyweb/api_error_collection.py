from dataclasses import dataclass
from collections.abc import Mapping
import re

@dataclass(frozen=True)
class FieldError:
    field: str
    code: str
    message: str
    def __post_init__(self):
        if not isinstance(self.field,str) or not self.field or len(self.field)>256 or not isinstance(self.code,str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}",self.code) or not isinstance(self.message,str) or not self.message or len(self.message)>1024:
            raise ValueError("Invalid field error")

def collect_errors(errors, *, maximum=100):
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid error limit")
    result={}
    seen=set()
    for index,error in enumerate(errors):
        if index>=maximum: raise ValueError("Too many errors")
        if not isinstance(error,FieldError): raise TypeError("Expected FieldError")
        key=(error.field,error.code,error.message)
        if key not in seen:
            seen.add(key)
            result.setdefault(error.field,[]).append({"code":error.code,"message":error.message})
    return result


def error_documents(errors,*,maximum=100):
    """Return deduplicated field errors as a flat JSON-compatible inventory."""
    grouped=collect_errors(errors,maximum=maximum)
    return [{"field":field,**error} for field,items in grouped.items() for error in items]

def field_error_from_dict(row):
    if not isinstance(row,Mapping) or set(row)!={"field","code","message"}: raise ValueError("Invalid field error")
    return FieldError(row["field"],row["code"],row["message"])

def field_error_inventory(rows,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid error budget")
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many errors")
    return tuple(field_error_from_dict(r) for r in rows)

def validation_field_errors(error,*,maximum=100):
    from .validation import ValidationError
    if not isinstance(error,ValidationError): raise TypeError("Expected validation error")
    return field_error_inventory(({"field":f,"code":"invalid","message":m} for f,ms in error.errors.items() for m in ms),maximum=maximum)

def error_count_by_code(errors,*,maximum=100):
    from collections import Counter
    return dict(Counter(row["code"] for row in error_documents(errors,maximum=maximum)))

def error_fields(errors,*,maximum=100):
    return tuple(collect_errors(errors,maximum=maximum))

def error_select(errors,fields,*,maximum=100):
    if not isinstance(fields,(list,tuple)) or len(fields)>1000: raise ValueError("Invalid field selection")
    return tuple(field_error_from_dict(r) for r in error_documents(errors,maximum=maximum) if r["field"] in fields)

def error_prefix(errors,prefix,*,maximum=100):
    if not isinstance(prefix,str) or not prefix: raise ValueError("Invalid prefix")
    return tuple(FieldError(prefix+"."+r["field"],r["code"],r["message"]) for r in error_documents(errors,maximum=maximum))

def error_message_bag(errors,*,maximum=100):
    from .message_bag import MessageBag
    return MessageBag({k:[r["message"] for r in rows] for k,rows in collect_errors(errors,maximum=maximum).items()})

def error_problem(errors,*,maximum=100):
    from .api_problem_details import ProblemDetails
    return ProblemDetails(422,"Validation failed").response({"errors":collect_errors(errors,maximum=maximum)})

def error_merge(left,right,*,maximum=100):
    from itertools import chain
    return tuple(field_error_from_dict(r) for r in error_documents(chain(left,right),maximum=maximum))

def error_translation_catalog(catalog):
    if not isinstance(catalog,dict) or len(catalog)>100:raise ValueError("Invalid catalog")
    result={}
    for locale,rows in catalog.items():
        if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z0-9-]{1,35}",locale) or not isinstance(rows,dict) or len(rows)>1000:raise ValueError("Invalid locale")
        result[locale]={}
        for code,message in rows.items():
            FieldError("field",code,message);result[locale][code]=message
    return result

def error_localized(errors,catalog,locale,*,fallback="en",maximum=100):
    catalog=error_translation_catalog(catalog)
    return tuple(FieldError(r["field"],r["code"],catalog.get(locale,{}).get(r["code"],catalog.get(fallback,{}).get(r["code"],r["message"]))) for r in error_documents(errors,maximum=maximum))

def error_public_fields(errors,allowed,*,maximum=100):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or len(allowed)>1000:raise ValueError("Invalid field policy")
    return tuple(field_error_from_dict(r) for r in error_documents(errors,maximum=maximum) if r["field"] in allowed)

def error_public_codes(errors,allowed,*,maximum=100):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or len(allowed)>1000:raise ValueError("Invalid code policy")
    return tuple(field_error_from_dict(r) for r in error_documents(errors,maximum=maximum) if r["code"] in allowed)

def error_field_aliases(errors,aliases,*,maximum=100):
    if not isinstance(aliases,dict) or len(aliases)>1000:raise ValueError("Invalid aliases")
    return tuple(FieldError(aliases.get(r["field"],r["field"]),r["code"],r["message"]) for r in error_documents(errors,maximum=maximum))

def error_json_document(errors,*,maximum=100,max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid budget")
    data={"message":"Validation failed","errors":collect_errors(errors,maximum=maximum)}
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("Error document exceeds budget")
    return raw

def error_json_response(errors,**options):
    from starlette.responses import Response
    return Response(error_json_document(errors,**options),status_code=422,media_type="application/json",headers={"Cache-Control":"no-store"})

def error_localized_response(errors,catalog,locale,*,fallback="en",maximum=100,max_bytes=65536):
    return error_json_response(error_localized(errors,catalog,locale,fallback=fallback,maximum=maximum),maximum=maximum,max_bytes=max_bytes)

def error_from_pydantic(error,public_messages,*,maximum=100):
    from itertools import islice
    from pydantic import ValidationError
    if not isinstance(error,ValidationError) or not isinstance(public_messages,dict):raise TypeError("Invalid error source")
    rows=tuple(islice(error.errors(include_input=False,include_context=False,include_url=False),maximum+1))
    if len(rows)>maximum:raise ValueError("Error budget exceeded")
    return tuple(FieldError(".".join(map(str,r["loc"])) or "body","invalid",public_messages.get(r["type"],"Invalid value")) for r in rows)

def error_catalog_coverage(errors,catalog,locale,*,maximum=100):
    catalog=error_translation_catalog(catalog)
    codes=error_count_by_code(errors,maximum=maximum)
    return tuple(k for k in codes if k not in catalog.get(locale,{}))
