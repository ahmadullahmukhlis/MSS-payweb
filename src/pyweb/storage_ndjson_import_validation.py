import json

def read_records(storage,name,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    if any(type(v) is not int or v<1 for v in (max_rows,max_bytes,max_line)):raise ValueError("Invalid import limits")
    total=0
    with storage.open_read(name) as stream:
        for index in range(max_rows+1):
            raw=stream.readline(max_line+1)
            if not raw:return
            total+=len(raw)
            if index>=max_rows or total>max_bytes or len(raw)>max_line:raise ValueError("Import budget exceeded")
            record=json.loads(raw.decode("utf-8"))
            if not isinstance(record,dict):raise ValueError("Expected object record")
            yield record
