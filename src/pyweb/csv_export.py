import csv
import io

def csv_rows(records, fields, *, spreadsheet_safe=True):
    fields=tuple(fields)
    if not fields or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid fields")
    def safe(v):
        if spreadsheet_safe and isinstance(v,str) and (v.lstrip().startswith(('=','+','-','@')) or v.startswith(('\t','\r','\n'))): return "'"+v
        return v
    buffer=io.StringIO(newline='')
    writer=csv.writer(buffer)
    writer.writerow([safe(v) for v in fields])
    yield buffer.getvalue()
    buffer.seek(0); buffer.truncate(0)
    for record in records:
        writer.writerow([safe(record.get(f,'')) for f in fields])
        yield buffer.getvalue()
        buffer.seek(0); buffer.truncate(0)
