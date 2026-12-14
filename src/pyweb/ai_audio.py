"""Explicit OpenAI-compatible speech synthesis and transcription."""
import json,re
from .ai import OpenAICompatible
FORMATS={"mp3":"audio/mpeg","wav":"audio/wav","flac":"audio/flac","ogg":"audio/ogg","webm":"audio/webm","m4a":"audio/mp4"}
def _model(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",value):raise ValueError("Invalid model")
    return value
def _read(provider,path,limit,types,**kwargs):
    if not isinstance(provider,OpenAICompatible):raise TypeError("Compatible provider required")
    if type(limit) is not int or not 1<=limit<=32*1024*1024:raise ValueError("Invalid response budget")
    headers={"Authorization":"Bearer "+provider.key,"Accept-Encoding":"identity"}
    with provider.client.stream("POST",provider.base+path,headers=headers,follow_redirects=False,**kwargs) as response:
        response.raise_for_status()
        if response.headers.get("content-type","").split(";",1)[0].lower().strip() not in types or response.headers.get("content-encoding","identity").lower()!="identity":raise ValueError("Unexpected media response")
        result=bytearray()
        for chunk in response.iter_raw():
            if len(result)+len(chunk)>limit:raise ValueError("Response exceeds budget")
            result.extend(chunk)
        if not result:raise ValueError("Empty media response")
        return bytes(result)
def speech(provider,text,*,model,voice,format="mp3",max_bytes=8388608):
    if not isinstance(text,str) or not text.strip() or len(text)>4096 or format not in ("mp3","wav","flac"):raise ValueError("Invalid speech request")
    if not isinstance(voice,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",voice):raise ValueError("Invalid voice")
    return _read(provider,"/audio/speech",max_bytes,{FORMATS[format],"audio/x-wav","application/octet-stream"},json={"model":_model(model),"input":text,"voice":voice,"response_format":format})
def transcribe(provider,audio,*,model,format="wav",language=None,max_bytes=1048576):
    if type(audio) is not bytes or not 1<=len(audio)<=24*1024*1024 or format not in FORMATS:raise ValueError("Invalid audio input")
    data={"model":_model(model),"response_format":"json"}
    if language is not None:
        if not isinstance(language,str) or not re.fullmatch(r"[a-z]{2}",language):raise ValueError("Invalid language")
        data["language"]=language
    raw=_read(provider,"/audio/transcriptions",max_bytes,{"application/json"},data=data,files={"file":("audio."+format,audio,FORMATS[format])})
    result=json.loads(raw)
    if not isinstance(result,dict) or not isinstance(result.get("text"),str):raise ValueError("Invalid transcription")
    return result["text"]
