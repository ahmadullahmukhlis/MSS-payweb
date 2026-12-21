import csv,io
def read_rows(text,*,delimiter=","):
    return list(csv.reader(io.StringIO(text,newline=""),delimiter=delimiter,strict=True))
def write_rows(rows,*,delimiter=","):
    out=io.StringIO(newline="")
    csv.writer(out,delimiter=delimiter,lineterminator="\r\n").writerows(rows)
    return out.getvalue()
def validate_header(header):
    if isinstance(header,(str,bytes)):raise ValueError("Invalid header")
    header=tuple(header)
    if not header or any(not isinstance(k,str) or not k.strip() for k in header) or len(set(header))!=len(header):raise ValueError("Invalid header")
    return header
def read_records(text,*,delimiter=","):
    rows=read_rows(text,delimiter=delimiter)
    if not rows:return []
    header=validate_header(rows[0])
    return [dict(zip(header,row,strict=True)) for row in rows[1:]]
def write_records(records,header,*,delimiter=","):
    header=validate_header(header)
    return write_rows([header]+[[record[k] for k in header] for record in records],delimiter=delimiter)
def select_columns(records,columns):
    columns=validate_header(columns)
    return [{k:r[k] for k in columns} for r in records]
def rename_columns(records,mapping):
    result=[]
    for record in records:
        keys=[mapping.get(k,k) for k in record]
        validate_header(keys)
        result.append(dict(zip(keys,record.values(),strict=True)))
    return result
def cast_columns(records,casts):
    return [{k:casts[k](v) if k in casts else v for k,v in r.items()} for r in records]
def required_columns(records,columns):
    return all(set(columns)<=set(r) for r in records)
def blank_to_none(records):
    return [{k:None if v=="" else v for k,v in r.items()} for r in records]
def spreadsheet_safe(value):
    if isinstance(value,str) and (value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n"))):
        return "'"+value
    return value
def safe_export(records,header):
    header=validate_header(header)
    return write_rows([[spreadsheet_safe(k) for k in header]]+[[spreadsheet_safe(r[k]) for k in header] for r in records])

def filter_records(records, predicate):
    return [dict(record) for record in records if predicate(record)]

def sort_records(records, column, *, descending=False):
    if type(descending) is not bool: raise ValueError('Invalid sort direction')
    return [dict(record) for record in sorted(records,key=lambda r:r[column],reverse=descending)]

def column_values(records, column):
    return [record[column] for record in records]

def distinct_records(records, columns):
    columns=validate_header(columns)
    result=[];seen=set()
    for record in records:
        key=tuple(record[column] for column in columns)
        if key not in seen:
            seen.add(key);result.append(dict(record))
    return result

def group_records(records, column):
    result={}
    for record in records: result.setdefault(record[column],[]).append(dict(record))
    return result

def with_column(records, column, callback):
    validate_header([column])
    return [dict(record,**{column:callback(record)}) for record in records]

def drop_columns(records, columns):
    columns=frozenset(validate_header(columns))
    return [{key:value for key,value in record.items() if key not in columns} for record in records]

def fill_missing(records, defaults):
    return [{**defaults,**record} for record in records]

def trim_columns(records, columns):
    columns=frozenset(validate_header(columns))
    return [{k:v.strip() if k in columns and isinstance(v,str) else v for k,v in record.items()} for record in records]

def record_header(records):
    return tuple(dict.fromkeys(key for record in records for key in record))

def header_difference(actual, expected):
    a, e = validate_header(actual), validate_header(expected)
    return {"missing": tuple(k for k in e if k not in a), "unexpected": tuple(k for k in a if k not in e)}

def read_records_with_header(text, expected, *, delimiter=",", exact_order=False):
    if type(exact_order) is not bool:
        raise TypeError("Expected boolean order policy")
    expected = validate_header(expected)
    rows = read_rows(text, delimiter=delimiter)
    if not rows:
        raise ValueError("Missing CSV header")
    actual = validate_header(rows[0])
    diff = header_difference(actual, expected)
    if any(diff.values()) or (exact_order and actual != expected):
        raise ValueError("CSV header mismatch")
    return [dict(zip(actual,row,strict=True)) for row in rows[1:]]

def nonblank_records(records):
    return [dict(r) for r in records if any(v is not None and (not isinstance(v,str) or v.strip()) for v in r.values())]

def row_numbers(records, *, start=2):
    if type(start) is not int or start < 1:
        raise ValueError("Invalid row number")
    return list(enumerate((dict(r) for r in records),start))

def duplicate_keys(records, columns):
    columns = validate_header(columns)
    seen, duplicates = set(), {}
    for index, row in enumerate(records, 2):
        key = tuple(row[c] for c in columns)
        if key in seen:
            duplicates.setdefault(key, []).append(index)
        seen.add(key)
    return duplicates

def index_records(records, columns):
    columns = validate_header(columns)
    result = {}
    for record in records:
        key = tuple(record[c] for c in columns)
        if key in result:
            raise ValueError("Duplicate record key")
        result[key] = dict(record)
    return result

def require_nonblank(records, columns):
    columns = validate_header(columns)
    return {index: tuple(c for c in columns if c not in row or row[c] is None or (isinstance(row[c],str) and not row[c].strip()))
            for index, row in enumerate(records,2)
            if any(c not in row or row[c] is None or (isinstance(row[c],str) and not row[c].strip()) for c in columns)}

def normalize_headers(header):
    return validate_header(k.strip().casefold() for k in validate_header(header))

def reorder_columns(records, columns):
    columns = validate_header(columns)
    result = []
    for record in records:
        if set(record) != set(columns):
            raise ValueError("Record schema mismatch")
        result.append({k: record[k] for k in columns})
    return result

def csv_byte_size(records, header, *, delimiter=","):
    return len(write_records(records, header, delimiter=delimiter).encode("utf-8"))
