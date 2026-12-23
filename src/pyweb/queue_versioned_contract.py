import json
from pydantic import BaseModel
from .orm_tools import sync_call

def versioned_job(schemas,upgrades,handler,*,with_context=False):
    if not isinstance(schemas,dict) or not 1<=len(schemas)<=32 or any(type(k) is not int or not isinstance(v,type) or not issubclass(v,BaseModel) for k,v in schemas.items()) or set(schemas)!=set(range(1,len(schemas)+1)) or not isinstance(upgrades,dict) or set(upgrades)!=set(range(1,len(schemas))) or any(not callable(v) for v in upgrades.values()) or not callable(handler) or type(with_context) is not bool:raise ValueError('Invalid versioned job contract')
    return {'schemas':dict(schemas),'upgrades':dict(upgrades),'handler':handler,'with_context':with_context}

def job_version(contract):
    return max(contract['schemas'])

def job_document(contract,version,payload,*,maximum=65536):
    if type(version) is not int or version not in contract['schemas'] or not isinstance(payload,dict) or type(maximum) is not int or not 1<=maximum<=1048576:raise ValueError('Invalid job document')
    raw=json.dumps(payload,allow_nan=False,separators=(',',':')).encode()
    if len(raw)>maximum:raise ValueError('Payload budget exceeded')
    model=contract['schemas'][version].model_validate_json(raw,strict=True)
    result=model.model_dump(mode='json')
    if len(json.dumps(result,allow_nan=False).encode())>maximum:raise ValueError('Payload budget exceeded')
    return {'version':version,'payload':result}

def job_decode(contract,envelope,*,maximum=65536):
    if not isinstance(envelope,dict) or set(envelope)!={'version','payload'}:raise ValueError('Invalid job envelope')
    return job_document(contract,envelope['version'],envelope['payload'],maximum=maximum)

def upgrade_job(contract,envelope,*,maximum=65536):
    row=job_decode(contract,envelope,maximum=maximum)
    while row['version']<job_version(contract):
        version=row['version'];payload=sync_call(contract['upgrades'][version],row['payload']);row=job_document(contract,version+1,payload,maximum=maximum)
    return row

def job_upgrade_preview(contract,envelope,*,maximum=65536):
    row=job_decode(contract,envelope,maximum=maximum);result=[row]
    while row['version']<job_version(contract):
        version=row['version'];row=job_document(contract,version+1,sync_call(contract['upgrades'][version],dict(row['payload'])),maximum=maximum);result.append(row)
    return tuple(result)

def job_invoke(contract,envelope,context=None,*,maximum=65536):
    row=upgrade_job(contract,envelope,maximum=maximum);model=contract['schemas'][row['version']].model_validate_json(json.dumps(row['payload']),strict=True)
    if contract['with_context']:
        if context is None:raise ValueError('Job context required')
        return sync_call(contract['handler'],model,context)
    return sync_call(contract['handler'],model)

def versioned_handler(contract,*,maximum=65536):
    if contract['with_context']:
        def invoke(payload,context):return job_invoke(contract,payload,context,maximum=maximum)
    else:
        def invoke(payload):return job_invoke(contract,payload,maximum=maximum)
    return invoke

def register_versioned_job(queue,name,contract,*,maximum=65536):
    handler=versioned_handler(contract,maximum=maximum);queue.register(name,handler,with_context=contract['with_context']);return handler

def dispatch_versioned_job(queue,name,contract,payload,*,session=None,delay=0,maximum=65536):
    if type(delay) is not int or delay<0:raise ValueError('Invalid delay')
    envelope=job_document(contract,job_version(contract),payload,maximum=maximum)
    return queue.dispatch(name,envelope,session=session,delay=delay)
