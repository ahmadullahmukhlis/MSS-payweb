"""Validate CSV inputs before returning any records to callers."""
import csv
import io
from .csv_records import validate_header


def admit_csv(text, *, header, max_bytes=1048576, max_rows=1000,
              max_cell_bytes=4096, delimiter=",", allow_blank=True):
    if type(max_bytes) is not int or not 1 <= max_bytes <= 10485760:
        raise ValueError("Invalid byte budget")
    if type(max_rows) is not int or not 0 <= max_rows <= 100000:
        raise ValueError("Invalid row budget")
    if type(max_cell_bytes) is not int or not 1 <= max_cell_bytes <= max_bytes:
        raise ValueError("Invalid cell budget")
    if delimiter not in (",", ";", "\t", "|") or type(allow_blank) is not bool:
        raise ValueError("Invalid CSV policy")
    if not isinstance(text, str):
        raise TypeError("Expected CSV text")
    if len(text.encode("utf-8")) > max_bytes:
        raise ValueError("CSV byte budget exceeded")
    header = validate_header(header)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        actual = next(reader, None)
        if actual is None or tuple(actual) != header:
            raise ValueError("Unexpected CSV header")
        result = []
        for row in reader:
            if len(result) >= max_rows:
                raise ValueError("CSV row budget exceeded")
            if len(row) != len(header):
                raise ValueError("CSV row width mismatch")
            if any(len(cell.encode("utf-8")) > max_cell_bytes for cell in row):
                raise ValueError("CSV cell budget exceeded")
            if not allow_blank and any(not cell.strip() for cell in row):
                raise ValueError("Blank CSV cell")
            result.append(dict(zip(header, row, strict=True)))
        return result
    except csv.Error as exc:
        raise ValueError("Malformed CSV input") from exc

def admit_csv_bytes(raw,**options):
    if not isinstance(raw,bytes): raise TypeError("Expected CSV bytes")
    maximum=options.get("max_bytes",1048576)
    if type(maximum) is not int or not 1<=maximum<=10485760 or len(raw)>maximum: raise ValueError("CSV byte budget exceeded")
    return admit_csv(raw.decode("utf-8-sig"),**options)

def admit_csv_stream(stream,**options):
    maximum=options.get("max_bytes",1048576)
    if type(maximum) is not int or not 1<=maximum<=10485760: raise ValueError("Invalid budget")
    return admit_csv_bytes(stream.read(maximum+1),**options)

def admit_csv_file(path,**options):
    with open(path,"rb") as stream: return admit_csv_stream(stream,**options)

def csv_integer(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r"[+-]?[0-9]{1,19}",value): raise ValueError("Invalid integer cell")
    return int(value)

def csv_decimal(value):
    import re
    from decimal import Decimal
    if not isinstance(value,str) or not re.fullmatch(r"[+-]?[0-9]{1,30}(?:\.[0-9]{1,18})?",value): raise ValueError("Invalid decimal cell")
    return Decimal(value)

def csv_boolean(value):
    if value not in ("true","false","1","0"): raise ValueError("Invalid boolean cell")
    return value in ("true","1")

def csv_iso_date(value):
    from datetime import date
    result=date.fromisoformat(value)
    if result.isoformat()!=value: raise ValueError("Invalid date cell")
    return result

def admit_typed_csv(text,*,header,parsers,**options):
    from .orm_tools import sync_call
    header=validate_header(header)
    if not isinstance(parsers,dict) or not parsers.keys()<=set(header) or any(not callable(v) for v in parsers.values()): raise ValueError("Invalid parser mapping")
    return [{k:sync_call(parsers[k],v) if k in parsers else v for k,v in row.items()} for row in admit_csv(text,header=header,**options)]

def admit_unique_csv(text,*,header,keys,**options):
    header=validate_header(header)
    if not isinstance(keys,(list,tuple)) or not keys or not set(keys)<=set(header): raise ValueError("Invalid unique keys")
    rows=admit_csv(text,header=header,**options); seen=set()
    for row in rows:
        key=tuple(row[k] for k in keys)
        if key in seen: raise ValueError("Duplicate CSV record")
        seen.add(key)
    return rows

def admit_validated_csv(text,*,header,validator,**options):
    from .orm_tools import sync_call
    if not callable(validator): raise TypeError("Expected validator")
    rows=admit_csv(text,header=header,**options)
    if any(sync_call(validator,dict(row)) is not True for row in rows): raise ValueError("CSV record rejected")
    return rows
