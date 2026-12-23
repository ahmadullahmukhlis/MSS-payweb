"""Bounded SSE text streaming for compatible chat completion providers."""
import json
from .ai import OpenAICompatible
def stream_text(provider,messages,*,max_bytes=1048576,max_events=4096,max_tokens=1024):
    if not isinstance(provider,OpenAICompatible):raise TypeError("Compatible provider required")
    if type(max_bytes) is not int or not 1<=max_bytes<=8388608 or type(max_events) is not int or not 1<=max_events<=16384 or type(max_tokens) is not int or not 1<=max_tokens<=8192:raise ValueError("Invalid streaming budget")
    if not isinstance(messages,list) or not 1<=len(messages)<=64 or any(not isinstance(m,dict) or set(m)!={"role","content"} or m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) for m in messages) or sum(len(m["content"].encode()) for m in messages)>65536:raise ValueError("Invalid messages")
    payload={"model":provider.model,"messages":messages,"stream":True,"n":1,"max_tokens":max_tokens}
    with provider.client.stream("POST",provider.base+"/chat/completions",json=payload,headers={"Authorization":"Bearer "+provider.key,"Accept":"text/event-stream","Accept-Encoding":"identity"},follow_redirects=False) as response:
        response.raise_for_status()
        if response.headers.get("content-type","").split(";",1)[0].strip().lower()!="text/event-stream" or response.headers.get("content-encoding","identity").lower()!="identity":raise ValueError("Invalid stream response")
        buffer=b"";total=events=0;finished=False
        for chunk in response.iter_raw():
            total+=len(chunk)
            if total>max_bytes:raise ValueError("Stream byte budget exceeded")
            buffer+=chunk
            while b"\n" in buffer:
                line,buffer=buffer.split(b"\n",1);line=line.rstrip(b"\r")
                if not line or line.startswith(b":"):continue
                if not line.startswith(b"data:"):raise ValueError("Unsupported SSE frame")
                events+=1
                if events>max_events:raise ValueError("Stream event budget exceeded")
                raw=line[5:].strip()
                if raw==b"[DONE]":
                    if not finished:raise ValueError("Incomplete stream")
                    return
                frame=json.loads(raw)
                choices=frame.get("choices") if isinstance(frame,dict) else None
                if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict):raise ValueError("Invalid stream choice")
                choice=choices[0];delta=choice.get("delta")
                if choice.get("index")!=0 or not isinstance(delta,dict) or finished or delta.get("tool_calls") or delta.get("refusal"):raise ValueError("Unsupported stream delta")
                reason=choice.get("finish_reason")
                if reason not in (None,"stop"):raise ValueError("Incomplete stream")
                content=delta.get("content")
                if content is not None:
                    if not isinstance(content,str):raise ValueError("Invalid stream content")
                    if content:yield content
                if reason=="stop":finished=True
        raise ValueError("Stream terminated without completion")

def stream_text_budget(value):
    if type(value) is not int or not 1<=value<=8388608: raise ValueError("Invalid output budget")
    return value

def stream_collect(chunks,*,maximum=1048576):
    maximum=stream_text_budget(maximum);parts=[];total=0
    for index,chunk in enumerate(chunks):
        if index>=16384 or not isinstance(chunk,str): raise ValueError("Invalid stream chunk")
        total+=len(chunk.encode("utf-8"))
        if total>maximum: raise ValueError("Output budget exceeded")
        parts.append(chunk)
    return "".join(parts)

def stream_collect_report(chunks,**options):
    import hashlib
    text=stream_collect(chunks,**options);raw=text.encode("utf-8")
    return {"text":text,"bytes":len(raw),"characters":len(text),"sha256":hashlib.sha256(raw).hexdigest()}

def stream_require_digest(chunks,expected,**options):
    import hmac
    report=stream_collect_report(chunks,**options)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(report["sha256"],expected): raise ValueError("Output digest mismatch")
    return report["text"]

def stream_complete(provider,messages,*,maximum=1048576,**options):
    rows=stream_text(provider,messages,**options)
    try: return stream_collect(rows,maximum=maximum)
    finally: rows.close()

def stream_complete_json(provider,messages,schema,*,maximum=65536,**options):
    from .ai_structured import _unique,_nonfinite,_finite_float
    from pydantic import BaseModel,ValidationError
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or schema.model_config.get('extra')!='forbid': raise TypeError('Closed Pydantic model required')
    text=stream_complete(provider,messages,maximum=maximum,**options)
    try: return schema.model_validate(json.loads(text,object_pairs_hook=_unique,parse_constant=_nonfinite,parse_float=_finite_float),strict=True)
    except (ValidationError,RecursionError): raise ValueError("Invalid structured stream") from None

def stream_publish(chunks,writer,*,maximum=1048576):
    from inspect import isawaitable
    if not callable(writer): raise TypeError("Expected writer")
    text=stream_collect(chunks,maximum=maximum)
    result=writer(text)
    if isawaitable(result):
        if hasattr(result,"close"): result.close()
        raise TypeError("Expected synchronous writer")
    return result

def stream_lines(chunks,*,maximum=1048576,max_line_bytes=65536):
    if type(max_line_bytes) is not int or not 1<=max_line_bytes<=1048576: raise ValueError("Invalid line budget")
    rows=stream_collect(chunks,maximum=maximum).splitlines()
    if any(len(v.encode("utf-8"))>max_line_bytes for v in rows): raise ValueError("Line budget exceeded")
    return tuple(rows)

def stream_nonempty(chunks,**options):
    text=stream_collect(chunks,**options)
    if not text.strip(): raise ValueError("Empty completion")
    return text

def stream_checked_transform(chunks,transform,*,maximum=1048576):
    if not callable(transform): raise TypeError("Expected transform")
    text=stream_collect(chunks,maximum=maximum);result=transform(text)
    if not isinstance(result,str):
        from inspect import iscoroutine
        if iscoroutine(result): result.close()
        raise TypeError("Expected text result")
    return stream_collect([result],maximum=maximum)
