"""CSV scalar settings with explicit size and record limits."""
import csv
from io import StringIO
def csv_values(value):
    if not isinstance(value,str) or len(value)>65536 or "\r" in value or "\n" in value: raise ValueError("Invalid CSV setting")
    if not value: return ()
    try: rows=list(csv.reader([value],strict=True))
    except csv.Error as exc: raise ValueError("Invalid CSV") from exc
    result=tuple(rows[0])
    if len(result)>1000 or any(len(v)>4096 or "\x00" in v for v in result): raise ValueError("CSV limit exceeded")
    return result
def csv_format(values):
    from itertools import islice
    rows=tuple(islice(values,1001))
    if len(rows)>1000 or any(not isinstance(v,str) or len(v)>4096 or any(c in v for c in "\r\n\x00") for v in rows): raise ValueError("Invalid fields")
    if not rows: return ""
    out=StringIO();csv.writer(out,lineterminator="\n").writerow(rows)
    value=out.getvalue()[:-1]
    csv_values(value)
    return value
def csv_count(value): return len(csv_values(value))
def csv_unique(value): return tuple(dict.fromkeys(csv_values(value)))
def csv_contains(value,item): return item in csv_values(value)
def csv_required(value):
    rows=csv_values(value)
    if not rows or any(not v for v in rows): raise ValueError("Nonempty fields required")
    return rows
def csv_exact(value,count):
    rows=csv_values(value)
    if type(count) is not int or count!=len(rows): raise ValueError("Field count mismatch")
    return rows
def csv_integer_values(value):
    from .config_integer_constraints import integer_value
    return tuple(map(integer_value,csv_values(value)))
def csv_merge(left,right): return csv_format((*csv_values(left),*csv_values(right)))
def csv_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid settings")
    return {k:csv_values(v) for k,v in values.items()}
