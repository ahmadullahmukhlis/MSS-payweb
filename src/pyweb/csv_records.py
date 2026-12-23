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


def iter_csv_rows(stream, *, delimiter=",", maximum_rows=100000):
    """Yield CSV records without loading the entire stream."""
    if type(maximum_rows) is not int or not 0 <= maximum_rows <= 1000000:
        raise ValueError("Invalid row budget")
    for index, row in enumerate(csv.reader(stream, delimiter=delimiter, strict=True)):
        if index >= maximum_rows:
            raise ValueError("CSV row budget exceeded")
        yield row


def iter_csv_records(stream, *, delimiter=",", maximum_records=100000):
    if type(maximum_records) is not int or not 0 <= maximum_records < 1000000:
        raise ValueError("Invalid record budget")
    rows = iter_csv_rows(stream, delimiter=delimiter, maximum_rows=maximum_records + 1)
    first = next(rows, None)
    if first is None:
        return
    header = validate_header(first)
    for row in rows:
        if len(row) != len(header):
            raise ValueError("CSV record width mismatch")
        yield dict(zip(header, row, strict=True))


def csv_record_batches(stream, size, *, delimiter=",", maximum_records=100000):
    from .batch_chunks import chunks
    return chunks(iter_csv_records(stream, delimiter=delimiter, maximum_records=maximum_records), size)


def csv_write_stream(stream, records, header, *, delimiter=",", maximum_records=100000):
    if type(maximum_records) is not int or not 0 <= maximum_records <= 1000000:
        raise ValueError("Invalid record budget")
    header = validate_header(header)
    writer = csv.writer(stream, delimiter=delimiter, lineterminator="\r\n")
    writer.writerow(header)
    count = 0
    for row in records:
        if count >= maximum_records:
            raise ValueError("CSV record budget exceeded")
        writer.writerow([row[key] for key in header])
        count += 1
    return count


def csv_safe_write_stream(stream, records, header, *, delimiter=",", maximum_records=100000):
    header = validate_header(header)
    safe_header = validate_header(spreadsheet_safe(key) for key in header)
    rows = ({safe: spreadsheet_safe(row[key]) for key, safe in zip(header, safe_header)} for row in records)
    return csv_write_stream(stream, rows, safe_header, delimiter=delimiter, maximum_records=maximum_records)


def csv_stream_count(stream, *, delimiter=",", maximum_records=100000):
    return sum(1 for _ in iter_csv_records(stream, delimiter=delimiter, maximum_records=maximum_records))


def csv_stream_header(stream, *, delimiter=","):
    first = next(csv.reader(stream, delimiter=delimiter, strict=True), None)
    if first is None:
        raise ValueError("Missing CSV header")
    return validate_header(first)


def csv_stream_project(source, target, columns, *, delimiter=",", maximum_records=100000):
    columns = validate_header(columns)
    return csv_write_stream(target, iter_csv_records(source, delimiter=delimiter, maximum_records=maximum_records), columns, delimiter=delimiter, maximum_records=maximum_records)


def csv_stream_validate(stream, predicate, *, delimiter=",", maximum_records=100000):
    if not callable(predicate):
        raise TypeError("Expected predicate")
    from .orm_tools import sync_call
    rejected = []
    for index, row in enumerate(iter_csv_records(stream, delimiter=delimiter, maximum_records=maximum_records), 1):
        result = sync_call(predicate, row)
        if type(result) is not bool:
            raise TypeError("Expected boolean validation result")
        if not result:
            rejected.append(index)
    return tuple(rejected)


def csv_stream_filter(source, target, header, predicate, *, delimiter=",", maximum_records=100000):
    if not callable(predicate):
        raise TypeError("Expected predicate")
    from .orm_tools import sync_call
    def accepted():
        for row in iter_csv_records(source, delimiter=delimiter, maximum_records=maximum_records):
            decision = sync_call(predicate, row)
            if type(decision) is not bool:
                raise TypeError("Expected boolean predicate")
            if decision:
                yield row
    return csv_write_stream(target, accepted(), header, delimiter=delimiter, maximum_records=maximum_records)

def record_count_by(records,column):
    from collections import Counter
    return dict(Counter(r[column] for r in records))

def require_unique(records,columns):
    items=list(records)
    if duplicate_keys(items,columns): raise ValueError('Duplicate record keys')
    return items

def record_key_set(records,columns):
    columns=validate_header(columns)
    return {tuple(r[k] for k in columns) for r in records}

def record_join(left,right,columns):
    columns=validate_header(columns)
    index={}
    for row in right:
        key=tuple(row[k] for k in columns)
        if key in index: raise ValueError('Duplicate right key')
        index[key]=dict(row)
    result=[]
    for row in left:
        match=index.get(tuple(row[k] for k in columns))
        if match is not None: result.append((dict(row),dict(match)))
    return result

def record_difference(left,right,columns):
    columns=validate_header(columns); keys=record_key_set(right,columns)
    return [dict(row) for row in left if tuple(row[k] for k in columns) not in keys]

def record_partition(records,predicate):
    from .orm_tools import sync_call
    accepted=[]; rejected=[]
    for row in records:
        decision=sync_call(predicate,dict(row))
        if type(decision) is not bool: raise TypeError('Expected boolean predicate')
        (accepted if decision else rejected).append(dict(row))
    return accepted,rejected

def record_validate(records,validator,*,maximum=1000):
    from itertools import islice
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid record budget')
    items=list(islice(records,maximum+1))
    if len(items)>maximum: raise ValueError('Too many records')
    errors={}
    for index,row in enumerate(items,2):
        result=sync_call(validator,dict(row))
        if result: errors[index]=result
    return errors

def record_merge_defaults(records,defaults):
    if not isinstance(defaults,dict): raise ValueError('Expected defaults')
    return [{**row,**{k:v for k,v in defaults.items() if k not in row or row[k] is None}} for row in records]

def record_index_page(records,*,offset=0,limit=100):
    from itertools import islice
    if type(offset) is not int or type(limit) is not int or not 0<=offset<=100000 or not 1<=limit<=1000: raise ValueError('Invalid page')
    items=list(islice(records,offset,offset+limit+1))
    return {'items':[dict(r) for r in items[:limit]],'next_offset':offset+limit if len(items)>limit else None}

def record_header_report(records,expected):
    expected=validate_header(expected)
    return {i:header_difference(tuple(row),expected) for i,row in enumerate(records,2) if set(row)!=set(expected)}
