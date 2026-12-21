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
