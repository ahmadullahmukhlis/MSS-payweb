import json
from itertools import islice
from starlette.responses import StreamingResponse

def ndjson_limits(*,max_line=65536,max_records=10000,max_total=16777216):
    if any(type(v) is not int for v in (max_line,max_records,max_total)) or not 1<=max_line<=1048576 or not 1<=max_records<=100000 or not max_line<=max_total<=67108864:raise ValueError('Invalid NDJSON budget')
    return max_line,max_records,max_total

def ndjson_decode(raw,*,max_line=65536):
    if type(raw) is not bytes or not 1<=len(raw)<=max_line:raise ValueError('Invalid NDJSON record')
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('Duplicate JSON key')
            result[key]=value
        return result
    def invalid(value):raise ValueError('Non-finite JSON value')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)
    if not isinstance(value,dict):raise ValueError('Expected JSON object')
    return value

def ndjson_encode(record,*,max_line=65536):
    if not isinstance(record,dict):raise ValueError('Expected JSON object')
    raw=json.dumps(record,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
    if len(raw)>max_line:raise ValueError('NDJSON record too large')
    return raw+b'\n'

def ndjson_records(chunks,**limits):
    max_line,max_records,max_total=ndjson_limits(**limits);pending=bytearray();total=count=0
    for chunk in chunks:
        if type(chunk) is not bytes:raise TypeError('Expected bytes')
        total+=len(chunk)
        if total>max_total:raise ValueError('NDJSON input exceeds budget')
        for index,piece in enumerate(chunk.split(b'\n')):
            if index:
                count+=1
                if count>max_records:raise ValueError('Record budget exceeded')
                yield ndjson_decode(bytes(pending).removesuffix(b'\r'),max_line=max_line);pending.clear()
            pending.extend(piece)
            if len(pending)>max_line+1:raise ValueError('NDJSON line too large')
    if pending:
        if count>=max_records:raise ValueError('Record budget exceeded')
        yield ndjson_decode(bytes(pending),max_line=max_line)

def ndjson_collect(chunks,**limits):
    return tuple(ndjson_records(chunks,**limits))

def ndjson_lines(records,**limits):
    max_line,max_records,max_total=ndjson_limits(**limits);total=0
    for index,record in enumerate(records):
        if index>=max_records:raise ValueError('Record budget exceeded')
        raw=ndjson_encode(record,max_line=max_line);total+=len(raw)
        if total>max_total:raise ValueError('NDJSON output exceeds budget')
        yield raw

def ndjson_response(records,**limits):
    ndjson_limits(**limits)
    # Prepare bounded data before sending response headers so malformed rows fail atomically.
    rows=tuple(ndjson_lines(records,**limits))
    return StreamingResponse(iter(rows),media_type='application/x-ndjson',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

def ndjson_content_type(headers):
    values=headers.getlist('content-type')
    if len(values)!=1 or values[0].split(';',1)[0].strip().lower() not in ('application/x-ndjson','application/ndjson'):raise ValueError('Expected NDJSON content type')
    return True

async def ndjson_request(request,**limits):
    ndjson_content_type(request.headers);max_line,max_records,max_total=ndjson_limits(**limits);chunks=[];size=0
    async for chunk in request.stream():
        size+=len(chunk)
        if size>max_total or len(chunks)>=100000:raise ValueError('Request budget exceeded')
        if chunk:chunks.append(chunk)
    return ndjson_collect(chunks,**limits)

def ndjson_validate_batch(records,validator,**limits):
    from .orm_tools import sync_call
    if not callable(validator):raise TypeError('Validator required')
    rows=tuple(ndjson_lines(records,**limits))
    return tuple(sync_call(validator,ndjson_decode(row[:-1],max_line=limits.get('max_line',65536))) for row in rows)
