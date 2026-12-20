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
