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
