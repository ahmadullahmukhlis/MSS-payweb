import hashlib
from contextlib import asynccontextmanager
from starlette.datastructures import UploadFile

def multipart_policy(*,text=(),files=(),required=(),max_files=10,max_fields=100,max_part_size=1048576,max_file_size=10485760):
    if any(not isinstance(v,(tuple,list)) or len(v)>100 or any(not isinstance(n,str) or not n.isidentifier() for n in v) or len(set(v))!=len(v) for v in (text,files,required)) or set(text)&set(files) or not set(required)<=set(text)|set(files):raise ValueError('Invalid form field policy')
    if any(type(v) is not int or not 1<=v<=limit for v,limit in ((max_files,100),(max_fields,1000),(max_part_size,16777216),(max_file_size,67108864))):raise ValueError('Invalid multipart budget')
    return {'text':tuple(text),'files':tuple(files),'required':tuple(required),'max_files':max_files,'max_fields':max_fields,'max_part_size':max_part_size,'max_file_size':max_file_size}

def multipart_content_type(headers):
    values=headers.getlist('content-type')
    if len(values)!=1 or len(values[0])>1024 or values[0].split(';',1)[0].strip().lower()!='multipart/form-data':raise ValueError('Expected multipart form')
    return values[0]

def multipart_fields(form,policy):
    policy=multipart_policy(**policy);result={};text=files=0
    for name,value in form.multi_items():
        if name in result:raise ValueError('Duplicate form field')
        if isinstance(value,UploadFile):
            files+=1
            if name not in policy['files'] or files>policy['max_files']:raise ValueError('Unexpected file field')
        else:
            text+=1
            if name not in policy['text'] or not isinstance(value,str) or len(value.encode('utf-8'))>policy['max_part_size'] or text>policy['max_fields']:raise ValueError('Unexpected text field')
        result[name]=value
    if not set(policy['required'])<=result.keys():raise ValueError('Required form field missing')
    return result

def multipart_filename(file):
    name=file.filename
    if not isinstance(name,str) or not 1<=len(name)<=255 or name in ('.','..') or any(c in name for c in ('/','\\')) or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError('Invalid upload filename')
    return name

def multipart_media_type(file,allowed):
    value=file.content_type
    if not isinstance(allowed,(tuple,list)) or not allowed or not isinstance(value,str) or value.split(';',1)[0].strip().lower() not in allowed:raise ValueError('Upload media type denied')
    return value.split(';',1)[0].strip().lower()

async def multipart_file_snapshot(file,*,maximum=10485760,allowed_types=None):
    if not isinstance(file,UploadFile) or type(maximum) is not int or not 1<=maximum<=67108864:raise ValueError('Invalid file budget')
    filename=multipart_filename(file)
    if allowed_types is not None:multipart_media_type(file,allowed_types)
    if file.size is not None and file.size>maximum:raise ValueError('Upload too large')
    await file.seek(0);data=await file.read(maximum+1)
    if len(data)>maximum:raise ValueError('Upload too large')
    return {'filename':filename,'content_type':file.content_type,'data':data,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}

async def multipart_file_snapshots(fields,policy,*,max_total=16777216,allowed_types=None):
    policy=multipart_policy(**policy)
    if type(max_total) is not int or not 1<=max_total<=67108864:raise ValueError('Invalid total budget')
    result={};total=0
    for name,value in fields.items():
        if isinstance(value,UploadFile):
            if name not in policy['files']:raise ValueError('Unexpected file field')
            row=await multipart_file_snapshot(value,maximum=min(policy['max_file_size'],max_total-total) if total<max_total else 1,allowed_types=(allowed_types or {}).get(name));total+=row['bytes']
            if total>max_total:raise ValueError('File budget exceeded')
            result[name]=row
    return result

def multipart_open(request,policy):
    policy=multipart_policy(**policy);multipart_content_type(request.headers)
    @asynccontextmanager
    async def context():
        async with request.form(max_files=policy['max_files'],max_fields=policy['max_fields'],max_part_size=policy['max_part_size']) as form:
            yield multipart_fields(form,policy)
    return context()

async def multipart_snapshot_request(request,policy,*,max_total=16777216,allowed_types=None):
    async with multipart_open(request,policy) as fields:
        return {'text':{k:v for k,v in fields.items() if isinstance(v,str)},'files':await multipart_file_snapshots(fields,policy,max_total=max_total,allowed_types=allowed_types)}

def multipart_dependency(policy,*,max_total=16777216,allowed_types=None):
    from fastapi import Request,HTTPException
    policy=multipart_policy(**policy)
    async def resolve(request:Request):
        try:return await multipart_snapshot_request(request,policy,max_total=max_total,allowed_types=allowed_types)
        except ValueError:raise HTTPException(422,'Invalid multipart form') from None
    return resolve
