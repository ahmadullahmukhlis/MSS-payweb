import json

def export_records(storage,name,records,*,max_rows=10000,max_bytes=10485760,max_line=None,overwrite=True):
    if type(max_rows) is not int or not 1<=max_rows<=1000000:raise ValueError("Invalid row budget")
    if type(max_bytes) is not int or not 1<=max_bytes<=2**31-1:raise ValueError("Invalid byte budget")
    if type(overwrite) is not bool or (max_line is not None and (type(max_line) is not int or not 1<=max_line<=max_bytes)):raise ValueError("Invalid export policy")
    encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False,separators=(",",":"))
    def chunks():
        for index,record in enumerate(records):
            if index>=max_rows:raise ValueError("Row budget exceeded")
            if not isinstance(record,dict):raise ValueError("Object record required")
            size=1
            for part in encoder.iterencode(record):
                raw=part.encode("utf-8")
                size+=len(raw)
                if size>(max_bytes if max_line is None else max_line):raise ValueError("Record budget exceeded")
                yield raw
            yield b"\n"
    return storage.put_stream(name,chunks(),max_bytes=max_bytes,overwrite=overwrite)
