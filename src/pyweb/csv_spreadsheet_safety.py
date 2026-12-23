import csv
import io

_PREFIXES=('=','+','-','@','\t','\r','\n')

def cell_risky(value):
    return isinstance(value,str) and (value.startswith(_PREFIXES) or value.lstrip().startswith(_PREFIXES[:4]))


def safe_cell(value):
    return "'"+value if cell_risky(value) else value


def safe_row(row):
    return [safe_cell(value) for value in row]


def safe_rows(rows):
    return (safe_row(row) for row in rows)


def risky_columns(row):
    return [i for i,value in enumerate(row) if cell_risky(value)]


def risky_count(rows):
    return sum(len(risky_columns(row)) for row in rows)


def safe_mapping(row):
    return {key:safe_cell(value) for key,value in row.items()}


def safe_csv(rows):
    out=io.StringIO(newline='')
    csv.writer(out).writerows(safe_rows(rows))
    return out.getvalue()


def safe_dict_csv(rows,fields):
    fields=tuple(fields)
    out=io.StringIO(newline='')
    writer=csv.writer(out)
    writer.writerow(safe_row(fields))
    writer.writerows(safe_row(row.get(key) for key in fields) for row in rows)
    return out.getvalue()


def reject_risky_row(row):
    row=list(row)
    if risky_columns(row): raise ValueError('Potential spreadsheet formula')
    return row

def risky_fields(row):
    return tuple(k for k,v in row.items() if cell_risky(v))

def require_safe_mapping(row):
    if risky_fields(row):raise ValueError('Potential spreadsheet formula')
    return dict(row)

def audit_rows(rows,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError('Invalid row budget')
    report={}
    for i,row in enumerate(islice(rows,maximum+1)):
        if i>=maximum:raise ValueError('Row budget exceeded')
        columns=risky_columns(row)
        if columns:report[i]=tuple(columns)
    return report

def safe_csv_stream(rows,*,max_row_bytes=1048576):
    if type(max_row_bytes) is not int or not 1<=max_row_bytes<=1048576:raise ValueError('Invalid row budget')
    for row in rows:
        out=io.StringIO(newline='');csv.writer(out).writerow(safe_row(row))
        chunk=out.getvalue().encode('utf-8')
        if len(chunk)>max_row_bytes:raise ValueError('Row exceeds budget')
        yield chunk

def safe_csv_bytes(rows,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError('Invalid export budget')
    result=bytearray()
    for chunk in safe_csv_stream(rows,max_row_bytes=min(maximum,1048576)):
        if len(result)+len(chunk)>maximum:raise ValueError('Export exceeds budget')
        result.extend(chunk)
    return bytes(result)

def safe_dict_stream(rows,fields,**options):
    from itertools import islice
    fields=tuple(islice(fields,257))
    if not 1<=len(fields)<=256 or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields):raise ValueError('Invalid fields')
    from collections.abc import Mapping
    from itertools import chain
    def values():
        for row in rows:
            if not isinstance(row,Mapping):raise TypeError('Expected mapping')
            yield [row.get(k) for k in fields]
    return safe_csv_stream(chain([fields],values()),**options)

def safe_csv_response(rows,filename,**options):
    import re
    from starlette.responses import StreamingResponse
    if not isinstance(filename,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}\.csv',filename):raise ValueError('Invalid filename')
    return StreamingResponse(safe_csv_stream(rows,**options),media_type='text/csv',headers={'Content-Disposition':f'attachment; filename="{filename}"','Cache-Control':'no-store'})

def safe_csv_write(stream,rows,*,maximum=1048576):
    data=safe_csv_bytes(rows,maximum=maximum)
    written=stream.write(data)
    if written!=len(data):raise OSError('Incomplete write')
    return written

def reject_risky_rows(rows):
    for row in rows:yield reject_risky_row(row)

def safe_export_report(rows,*,maximum=10000,max_bytes=1048576):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError('Invalid row budget')
    items=[tuple(row) for row in islice(rows,maximum+1)]
    if len(items)>maximum:raise ValueError('Row budget exceeded')
    data=safe_csv_bytes(items,maximum=max_bytes)
    return {'rows':len(items),'sanitized_cells':risky_count(items),'bytes':len(data)}
