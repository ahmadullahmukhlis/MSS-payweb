import codecs,json,re
from dataclasses import dataclass
from itertools import islice

def sse_limits(*,maximum=1048576,max_events=1000,max_line=65536):
    if any(type(v) is not int for v in (maximum,max_events,max_line)) or not 1<=max_line<=maximum<=67108864 or not 1<=max_events<=100000:raise ValueError('Invalid SSE budget')
    return maximum,max_events,max_line

def sse_lines(chunks,*,maximum=1048576,max_line=65536):
    sse_limits(maximum=maximum,max_line=max_line);decoder=codecs.getincrementaldecoder('utf-8-sig')('strict');pending='';total=0
    for chunk in chunks:
        if type(chunk) is not bytes:raise TypeError('Expected bytes')
        total+=len(chunk)
        if total>maximum:raise ValueError('SSE input budget exceeded')
        pending+=decoder.decode(chunk)
        while (index:=next((i for i,c in enumerate(pending) if c in '\r\n'),-1))>=0:
            if pending[index]=='\r' and index==len(pending)-1:break
            line=pending[:index];skip=2 if pending[index:index+2]=='\r\n' else 1;pending=pending[index+skip:]
            if len(line.encode())>max_line:raise ValueError('SSE line budget exceeded')
            yield line
        if len(pending.encode())>max_line+1:raise ValueError('SSE line budget exceeded')
    pending+=decoder.decode(b'',final=True)
    if pending.endswith('\r'):yield pending[:-1]
    elif pending:yield pending

def sse_field(line):
    if not isinstance(line,str):raise TypeError('Expected SSE line')
    if line.startswith(':'):return None
    name,sep,value=line.partition(':')
    return name,value.removeprefix(' ') if sep else ''

def sse_events(chunks,*,maximum=1048576,max_events=1000,max_line=65536,last_id=''):
    sse_limits(maximum=maximum,max_events=max_events,max_line=max_line);data=[];event='';retry=None;count=0
    for line in sse_lines(chunks,maximum=maximum,max_line=max_line):
        if line=='':
            if data:
                count+=1
                if count>max_events:raise ValueError('SSE event budget exceeded')
                yield {'event':event or 'message','id':last_id,'data':'\n'.join(data),'retry':retry}
            data=[];event='';retry=None;continue
        field=sse_field(line)
        if field is None:continue
        name,value=field
        if name=='data':data.append(value)
        elif name=='event':event=value
        elif name=='id' and '\x00' not in value:last_id=value
        elif name=='retry' and value.isascii() and value.isdecimal() and len(value)<=9:retry=int(value)

def sse_json(event):
    def pairs(rows):
        result=dict(rows)
        if len(result)!=len(rows):raise ValueError('Duplicate JSON key')
        return result
    def invalid(value):raise ValueError('Invalid JSON constant')
    return json.loads(event['data'],object_pairs_hook=pairs,parse_constant=invalid)

def sse_json_events(chunks,**limits):
    for row in sse_events(chunks,**limits):yield {**row,'data':sse_json(row)}

def sse_cursor(value):
    if not isinstance(value,str) or len(value)>256 or any(ord(c)<32 or ord(c)>126 for c in value):raise ValueError('Invalid SSE cursor')
    return value

def sse_request_headers(last_id=''):
    last_id=sse_cursor(last_id);headers={'Accept':'text/event-stream','Cache-Control':'no-cache','Accept-Encoding':'identity'}
    if last_id:headers['Last-Event-ID']=last_id
    return headers

def sse_validate_response(response):
    if response.status_code!=200 or response.headers.get('content-type','').split(';',1)[0].strip().lower()!='text/event-stream':raise ValueError('Unexpected SSE response')
    if response.headers.get('content-encoding','identity').lower()!='identity':raise ValueError('Encoded SSE unsupported')
    return response

def sse_subscribe(client,policy,url,*,last_id='',**limits):
    from .http_client_origin_policy import OriginPolicy
    if not isinstance(policy,OriginPolicy):raise TypeError('Origin policy required')
    sse_limits(**limits)
    with client.stream('GET',policy.check(url),headers=sse_request_headers(last_id),follow_redirects=False) as response:
        sse_validate_response(response);yield from sse_events(response.iter_bytes(),last_id=last_id,**limits)
