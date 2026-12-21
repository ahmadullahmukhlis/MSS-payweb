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
