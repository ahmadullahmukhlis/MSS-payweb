import json

def export_records(storage,name,records,*,max_rows=10000,max_bytes=10485760):
    if type(max_rows) is not int or not 1<=max_rows<=1000000:raise ValueError("Invalid row budget")
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid byte budget")
    def chunks():
        for index,record in enumerate(records):
            if index>=max_rows:raise ValueError("Row budget exceeded")
            if not isinstance(record,dict):raise ValueError("Object record required")
            yield (json.dumps(record,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode("utf-8")
    return storage.put_stream(name,chunks(),max_bytes=max_bytes)
