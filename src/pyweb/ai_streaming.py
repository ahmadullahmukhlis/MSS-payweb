"""Text-only Chat Completions streaming for compatible providers."""
import json
from .ai import OpenAICompatible

def text_events(chunks,*,max_bytes=1048576,max_line=65536):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216 or type(max_line) is not int or not 1<=max_line<=1048576:
        raise ValueError("Invalid streaming limits")
    pending=b""
    total=0
    for chunk in chunks:
        if not isinstance(chunk,bytes): raise ValueError("Expected response bytes")
        total+=len(chunk)
        if total>max_bytes: raise ValueError("Stream exceeds byte limit")
        pending+=chunk
        while b"\n" in pending:
            line,pending=pending.split(b"\n",1)
            if len(line)>max_line: raise ValueError("Stream line too large")
            line=line.rstrip(b"\r")
            if not line.startswith(b"data:"): continue
            payload=line[5:].strip()
            if payload==b"[DONE]": return
            event=json.loads(payload)
            if not isinstance(event,dict) or "error" in event: raise ValueError("Provider stream error")
            choices=event.get("choices")
            if not isinstance(choices,list) or len(choices)>1: raise ValueError("Unsupported choice stream")
            if not choices: continue
            choice=choices[0]
            delta=choice.get("delta",{})
            if not isinstance(delta,dict) or choice.get("index",0)!=0 or delta.get("tool_calls") or delta.get("function_call"):
                raise ValueError("Only text streaming is supported")
            content=delta.get("content")
            if content is not None and not isinstance(content,str): raise ValueError("Invalid text delta")
            if content: yield content
        if len(pending)>max_line: raise ValueError("Stream line too large")
    raise ValueError("Provider stream ended without completion marker")

class StreamingProvider(OpenAICompatible):
    def stream(self,messages,*,max_bytes=1048576):
        with self.client.stream("POST",self.base+"/chat/completions",
            json={"model":self.model,"messages":messages,"stream":True,"n":1},
            headers={"Authorization":"Bearer "+self.key,"Accept":"text/event-stream","Accept-Encoding":"identity"},
            follow_redirects=False) as response:
            response.raise_for_status()
            if response.headers.get("Content-Type","").split(";")[0].strip().lower()!="text/event-stream":
                raise ValueError("Expected event stream")
            if response.headers.get("Content-Encoding","identity").lower()!="identity":
                raise ValueError("Compressed streams are unsupported")
            yield from text_events(response.iter_raw(),max_bytes=max_bytes)

def bounded_text(events,*,maximum=65536):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError('Invalid output budget')
    total=0
    for value in events:
        if not isinstance(value,str):raise TypeError('Expected text')
        total+=len(value.encode('utf-8'))
        if total>maximum:raise ValueError('Output exceeds budget')
        yield value

def collect_text(events,*,maximum=65536):
    return ''.join(bounded_text(events,maximum=maximum))

def collect_stream(chunks,*,max_bytes=1048576,max_line=65536,maximum=65536):
    return collect_text(text_events(chunks,max_bytes=max_bytes,max_line=max_line),maximum=maximum)

def stream_report(events,*,maximum=65536):
    count=characters=size=0
    for text in bounded_text(events,maximum=maximum):
        count+=1;characters+=len(text);size+=len(text.encode('utf-8'))
    return {'events':count,'characters':characters,'bytes':size}

def coalesce_text(events,*,minimum=64,maximum=65536):
    if type(minimum) is not int or not 1<=minimum<=65536:raise ValueError('Invalid chunk size')
    parts=[];size=0
    for text in bounded_text(events,maximum=maximum):
        parts.append(text);size+=len(text.encode('utf-8'))
        if size>=minimum:yield ''.join(parts);parts=[];size=0
    if parts:yield ''.join(parts)

def consume_text(events,callback,*,maximum=65536):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Expected callback')
    count=0
    for text in bounded_text(events,maximum=maximum):sync_call(callback,text);count+=1
    return count

def stream_to_writer(events,writer,*,maximum=65536):
    if not callable(getattr(writer,'write',None)):raise TypeError('Expected writer')
    count=0
    for text in bounded_text(events,maximum=maximum):
        if writer.write(text)!=len(text):raise OSError('Incomplete write')
        count+=len(text)
    return count

def stream_text_digest(events,*,maximum=65536):
    import hashlib
    h=hashlib.sha256()
    for text in bounded_text(events,maximum=maximum):h.update(text.encode('utf-8'))
    return h.hexdigest()

def provider_collect(provider,messages,*,maximum=65536,max_bytes=1048576):
    if not isinstance(provider,StreamingProvider):raise TypeError('Streaming provider required')
    from contextlib import closing
    with closing(provider.stream(messages,max_bytes=max_bytes)) as events:return collect_text(events,maximum=maximum)

def provider_consume(provider,messages,callback,*,maximum=65536,max_bytes=1048576):
    if not isinstance(provider,StreamingProvider):raise TypeError('Streaming provider required')
    from contextlib import closing
    with closing(provider.stream(messages,max_bytes=max_bytes)) as events:return consume_text(events,callback,maximum=maximum)
