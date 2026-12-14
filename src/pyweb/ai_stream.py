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
