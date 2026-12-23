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

def audio_format(value):
    if not isinstance(value,str) or value not in FORMATS:raise ValueError('Invalid audio format')
    return FORMATS[value]

def audio_input_report(audio,format='wav'):
    media=audio_format(format)
    if type(audio) is not bytes or not 1<=len(audio)<=24*1024*1024:raise ValueError('Invalid audio input')
    return {'format':format,'media_type':media,'bytes':len(audio)}

def audio_language(language):
    if language is not None and (not isinstance(language,str) or not re.fullmatch(r'[a-z]{2}',language)):raise ValueError('Invalid language')
    return language

def speech_request(text,*,model,voice,format='mp3'):
    if not isinstance(text,str) or not text.strip() or len(text)>4096 or format not in ('mp3','wav','flac') or not isinstance(voice,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',voice):raise ValueError('Invalid speech request')
    return {'model':_model(model),'input':text,'voice':voice,'response_format':format}

def transcription_request(audio,*,model,format='wav',language=None):
    audio_input_report(audio,format);audio_language(language)
    data={'model':_model(model),'response_format':'json'}
    if language is not None:data['language']=language
    return {'data':data,'files':{'file':('audio.'+format,audio,FORMATS[format])}}

def speech_segments(text,*,maximum=4096,max_segments=100):
    if not isinstance(text,str) or not text.strip() or type(maximum) is not int or not 1<=maximum<=4096 or type(max_segments) is not int or not 1<=max_segments<=100:raise ValueError('Invalid speech segmentation')
    if len(text)>maximum*max_segments:raise ValueError('Speech exceeds segment budget')
    parts=[]
    while text:
        end=min(maximum,len(text))
        if end<len(text):
            boundary=text.rfind(' ',0,end+1)
            if boundary>0:end=boundary
        part=text[:end];text=text[end:].lstrip()
        if part.strip():parts.append(part)
        if len(parts)>max_segments:raise ValueError('Too many segments')
    return tuple(parts)

def speech_batch(provider,texts,*,model,voice,format='mp3',max_total=8388608):
    if type(max_total) is not int or not 1<=max_total<=32*1024*1024 or not isinstance(texts,(list,tuple)) or not 1<=len(texts)<=100:raise ValueError('Invalid speech batch')
    for text in texts:speech_request(text,model=model,voice=voice,format=format)
    result=[];remaining=max_total
    for text in texts:
        if remaining<=0:raise ValueError('Audio budget exceeded')
        value=speech(provider,text,model=model,voice=voice,format=format,max_bytes=remaining);remaining-=len(value);result.append(value)
    return tuple(result)

def transcribe_batch(provider,items,*,model,format='wav',language=None,max_total=1048576):
    if not isinstance(items,(tuple,list)) or not 1<=len(items)<=32 or type(max_total) is not int or not 1<=max_total<=32*1024*1024:raise ValueError('Invalid transcription batch')
    for audio in items:transcription_request(audio,model=model,format=format,language=language)
    if sum(map(len,items))>32*1024*1024:raise ValueError('Input budget exceeded')
    remaining=max_total;result=[]
    for audio in items:
        if remaining<=0:raise ValueError('Output budget exceeded')
        text=transcribe(provider,audio,model=model,format=format,language=language,max_bytes=remaining);remaining-=len(text.encode());result.append(text)
    return tuple(result)

def audio_digest(audio,format='wav'):
    import hashlib
    audio_input_report(audio,format)
    return hashlib.sha256(audio).hexdigest()

def audio_response(audio,*,format='mp3',filename=None):
    from starlette.responses import Response
    info=audio_input_report(audio,format);headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}
    if filename is not None:
        if not isinstance(filename,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}\.'+re.escape(format),filename):raise ValueError('Invalid filename')
        headers['Content-Disposition']=f'attachment; filename="{filename}"'
    return Response(audio,media_type=info['media_type'],headers=headers)
