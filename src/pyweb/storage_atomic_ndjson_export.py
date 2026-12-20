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

def encode_record(record):
    if not isinstance(record,dict) or any(not isinstance(k,str) for k in record):raise ValueError("Object record required")
    return (json.dumps(record,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode("utf-8")

def bounded_records(records,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    if type(max_rows) is not int or not 1<=max_rows<=1000000 or any(type(v) is not int or v<1 for v in (max_bytes,max_line)):raise ValueError("Invalid export budget")
    total=0
    for index,row in enumerate(records):
        if index>=max_rows:raise ValueError("Row budget exceeded")
        chunk=encode_record(row);total+=len(chunk)
        if len(chunk)>max_line or total>max_bytes:raise ValueError("Byte budget exceeded")
        yield chunk

def encode_records(records,**limits):
    return b"".join(bounded_records(records,**limits))

def record_size(record):
    return len(encode_record(record))

def export_manifest(records,**limits):
    import hashlib
    digest=hashlib.sha256();count=size=0
    for chunk in bounded_records(records,**limits):
        digest.update(chunk);count+=1;size+=len(chunk)
    return {"rows":count,"bytes":size,"sha256":digest.hexdigest()}

def export_checked(storage,name,records,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    return storage.put_stream(name,bounded_records(records,max_rows=max_rows,max_bytes=max_bytes,max_line=max_line),max_bytes=max_bytes)

def project_records(records,fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)):raise ValueError("Expected field collection")
    fields=tuple(islice(fields,101))
    if not fields or len(fields)>100 or any(not isinstance(f,str) for f in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid field selection")
    for row in records:
        if not isinstance(row,dict) or not set(fields)<=row.keys():raise ValueError("Missing projected field")
        yield {f:row[f] for f in fields}

def export_projection(storage,name,records,fields,**limits):
    return export_checked(storage,name,project_records(records,fields),**limits)

def verify_manifest(records,expected,**limits):
    return export_manifest(records,**limits)==expected

def export_with_manifest(storage,name,records,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    import hashlib
    digest=hashlib.sha256();count=size=0
    def chunks():
        nonlocal count,size
        for chunk in bounded_records(records,max_rows=max_rows,max_bytes=max_bytes,max_line=max_line):
            digest.update(chunk);count+=1;size+=len(chunk);yield chunk
    result=storage.put_stream(name,chunks(),max_bytes=max_bytes)
    return {"result":result,"manifest":{"rows":count,"bytes":size,"sha256":digest.hexdigest()}}

