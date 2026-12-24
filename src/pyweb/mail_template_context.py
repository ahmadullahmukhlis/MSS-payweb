from collections.abc import Mapping
from copy import deepcopy

def template_context(values, *, required=(), defaults=None, allowed=None):
    if not isinstance(values,Mapping) or (defaults is not None and not isinstance(defaults,Mapping)):
        raise TypeError("Expected mapping")
    result=dict(defaults or {})
    result.update(values)
    if any(not isinstance(k,str) or not k.isidentifier() for k in result):
        raise ValueError("Invalid context key")
    from itertools import islice
    if len(result)>1000:raise ValueError('Context exceeds budget')
    if allowed is not None:
        if isinstance(allowed,(str,bytes)):raise ValueError('Invalid allowed keys')
        allowed=tuple(islice(allowed,1001))
        if len(allowed)>1000 or any(not isinstance(k,str) or not k.isidentifier() for k in allowed) or not set(result)<=set(allowed):raise ValueError('Unexpected context key')
    if isinstance(required,(str,bytes)): raise TypeError("Expected required keys")
    required=tuple(islice(required,1001))
    if len(required)>1000 or any(not isinstance(k,str) for k in required):raise ValueError('Invalid required keys')
    if any(k not in result or result[k] is None for k in required):
        raise ValueError("Missing template context")
    return deepcopy(result)

def required_context(values,*keys):
    return template_context(values,required=keys)

def context_missing(values,keys):
    if not isinstance(values,Mapping) or not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid context selection')
    return tuple(k for k in dict.fromkeys(keys) if k not in values or values[k] is None)

def context_only(values,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid keys')
    return template_context({k:values[k] for k in keys if k in values})

def context_except(values,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid keys')
    return template_context({k:v for k,v in values.items() if k not in keys})

def context_merge(*layers):
    if not 1<=len(layers)<=32 or any(not isinstance(layer,Mapping) for layer in layers): raise ValueError('Invalid context layers')
    result={}
    for layer in layers: result.update(template_context(layer))
    return template_context(result)

def context_defaults(values,defaults):
    return template_context(values,defaults=defaults)

def context_validate(values,**options):
    try: template_context(values,**options)
    except (ValueError,TypeError): return False
    return True

def context_batch(values,**options):
    if not isinstance(values,(list,tuple)) or len(values)>100: raise ValueError('Invalid context batch')
    return tuple(template_context(value,**options) for value in values)

def context_with(values,key,value):
    return template_context({**template_context(values),key:value})

def context_json(values,*,max_bytes=65536):
    from .json_serialization import dumps
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid context budget')
    raw=dumps(template_context(values))
    if len(raw.encode('utf-8'))>max_bytes: raise ValueError('Context exceeds budget')
    return raw


def context_schema(*,required=(),optional=(),defaults=None):
    from .validation_mapping_keys import key_schema
    r,o=key_schema(required,optional);values=template_context(defaults or {},allowed=r|o)
    return {'required':tuple(sorted(r)),'optional':tuple(sorted(o)),'defaults':values}


def context_apply_schema(values,schema):
    if not isinstance(schema,dict) or set(schema)!={'required','optional','defaults'}: raise ValueError('Invalid context schema')
    row=context_schema(**schema)
    return template_context(values,required=row['required'],allowed=(*row['required'],*row['optional']),defaults=row['defaults'])


def context_schema_errors(values,schema):
    if not isinstance(values,Mapping): raise TypeError('Expected mapping')
    row=context_schema(**schema);merged={**row['defaults'],**values}
    return {'missing':context_missing(merged,row['required']),'unexpected':tuple(sorted(set(merged)-set((*row['required'],*row['optional']))))}


def context_checked(values,schema,validators):
    from .orm_tools import sync_call
    rows=context_apply_schema(values,schema)
    if not isinstance(validators,Mapping) or not set(validators)<=set((*schema['required'],*schema['optional'])) or any(not callable(v) for v in validators.values()): raise ValueError('Invalid validators')
    validators=dict(validators)
    if any(k in validators and sync_call(validators[k],deepcopy(v)) is not True for k,v in rows.items()): raise ValueError('Invalid template value')
    return rows


def context_template_fields(template):
    import re
    from string import Formatter
    if not isinstance(template,str) or len(template)>65536: raise ValueError('Invalid template')
    fields=[]
    for literal,name,spec,conversion in Formatter().parse(template):
        if name is None: continue
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,127}',name) or spec or conversion: raise ValueError('Only flat placeholders supported')
        fields.append(name)
        if len(fields)>1000: raise ValueError('Too many placeholders')
    return tuple(dict.fromkeys(fields))


def context_render_text(template,values,*,max_bytes=65536):
    from string import Formatter
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid render budget')
    fields=context_template_fields(template);rows=template_context(values,required=fields);out=[];total=0
    for literal,name,_,_ in Formatter().parse(template):
        part=literal
        if name is not None:
            value=rows[name]
            if type(value) not in (str,int,float,bool): raise ValueError('Expected scalar template value')
            if isinstance(value,str) and len(value)>max_bytes: raise ValueError('Template value too large')
            part+=str(value)
        total+=len(part.encode())
        if total>max_bytes: raise ValueError('Rendered output exceeds budget')
        out.append(part)
    return ''.join(out)


def context_render_html(template,values,*,max_bytes=65536):
    from html import escape
    fields=context_template_fields(template);rows=template_context(values,required=fields);escaped={}
    for k in fields:
        v=rows[k]
        if type(v) not in (str,int,float,bool): raise ValueError('Expected scalar')
        if isinstance(v,str) and len(v)>max_bytes: raise ValueError('Value too large')
        escaped[k]=escape(str(v),quote=True)
    return context_render_text(template,escaped,max_bytes=max_bytes)


def context_render_subject(template,values):
    result=context_render_text(template,values,max_bytes=512)
    if not result or any(ord(c)<32 or ord(c)==127 for c in result): raise ValueError('Invalid rendered subject')
    return result


def context_render_message(subject,body,values,*,html=False,max_bytes=65536):
    if type(html) is not bool: raise ValueError('Invalid rendering mode')
    return {'subject':context_render_subject(subject,values),'body':(context_render_html if html else context_render_text)(body,values,max_bytes=max_bytes)}


def context_renderer(schema,*,subject,body,html=False,max_bytes=65536):
    row=context_schema(**schema);required=set((*row['required'],*row['optional']))
    if not set((*context_template_fields(subject),*context_template_fields(body)))<=required: raise ValueError('Template references unknown context')
    return lambda values:context_render_message(subject,body,context_apply_schema(values,row),html=html,max_bytes=max_bytes)

def template_definition(subject,body,schema,*,html=False,max_bytes=65536):
    if type(html) is not bool or type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError("Invalid template policy")
    schema=context_schema(**schema)
    context_renderer(schema,subject=subject,body=body,html=html,max_bytes=max_bytes)
    return {"subject":subject,"body":body,"schema":schema,"html":html,"max_bytes":max_bytes}

def template_registry(templates):
    if not isinstance(templates,dict) or len(templates)>100 or any(not isinstance(k,str) or not k or len(k)>128 for k in templates): raise ValueError("Invalid template inventory")
    return {k:template_definition(**v) for k,v in templates.items()}

def template_registry_fields(templates):
    return {k:tuple(dict.fromkeys((*context_template_fields(v["subject"]),*context_template_fields(v["body"])))) for k,v in template_registry(templates).items()}

def template_render_named(templates,name,values):
    row=template_registry(templates)[name]
    return context_renderer(row["schema"],subject=row["subject"],body=row["body"],html=row["html"],max_bytes=row["max_bytes"])(values)

def template_render_batch(templates,entries,*,maximum=100,max_total=1048576):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000 or type(max_total) is not int or not 1<=max_total<=10485760: raise ValueError("Invalid render budget")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many messages")
    templates=template_registry(templates)
    result=[];size=0
    for name,values in rows:
        row=template_render_named(templates,name,values)
        size+=len(row["subject"].encode())+len(row["body"].encode())
        if size>max_total: raise ValueError("Rendered batch exceeds budget")
        result.append(row)
    return tuple(result)

def template_registry_merge(left,right):
    a,b=template_registry(left),template_registry(right)
    if a.keys()&b.keys(): raise ValueError("Duplicate template")
    return template_registry({**a,**b})

def template_registry_select(templates,names):
    rows=template_registry(templates)
    if not isinstance(names,(list,tuple)) or len(names)>100: raise ValueError("Invalid selection")
    return {k:rows[k] for k in dict.fromkeys(names)}

def template_registry_changes(before,after):
    a,b=template_registry(before),template_registry(after)
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def template_context_report(templates,name,values):
    row=template_registry(templates)[name]
    errors=context_schema_errors(values,row["schema"])
    fields=template_registry_fields({name:row})[name]
    effective={**row["schema"]["defaults"],**values}
    return {**errors,"unresolved":context_missing(effective,fields)}

def template_digest(templates,name):
    from .json_serialization import json_digest
    return json_digest(template_registry(templates)[name])

def template_required_fields(templates,name):
    return template_registry_fields(templates)[name]

def _render_manifest(row):
    import hashlib,json
    raw=json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    return {'subject_bytes':len(row['subject'].encode()),'body_bytes':len(row['body'].encode()),'sha256':hashlib.sha256(raw).hexdigest()}

def template_render_manifest(templates,name,values):
    return _render_manifest(template_render_named(templates,name,values))

def template_render_checked(templates,name,values,*,expected_sha256):
    import hmac,re
    if not isinstance(expected_sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',expected_sha256): raise ValueError('Invalid digest')
    row=template_render_named(templates,name,values)
    if not hmac.compare_digest(_render_manifest(row)['sha256'],expected_sha256): raise ValueError('Render mismatch')
    return row

def template_render_authorized(templates,name,values,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError('Rendering denied')
    registry=template_registry(templates)
    snapshot=template_context(values)
    if name not in registry:raise ValueError('Unknown template')
    if sync_call(authorize,actor,name) is not True:raise PermissionError('Rendering denied')
    return template_render_named(registry,name,snapshot)

def template_batch_preflight(templates,entries,*,maximum=100,max_total=1048576):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch')
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum: raise ValueError('Batch exceeds budget')
    return template_render_batch(templates,rows,maximum=maximum,max_total=max_total)

def template_batch_authorized(templates,entries,*,actor,authorize,maximum=100,max_total=1048576):
    from itertools import islice
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError('Rendering denied')
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch')
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,(list,tuple)) or len(v)!=2 for v in rows): raise ValueError('Invalid batch')
    registry=template_registry(templates)
    prepared=[]
    for name,values in rows:
        if not isinstance(name,str) or name not in registry:raise ValueError('Unknown template')
        prepared.append((name,template_context(values)))
    if any(sync_call(authorize,actor,name) is not True for name,_ in prepared):raise PermissionError('Rendering denied')
    return template_batch_preflight(registry,prepared,maximum=maximum,max_total=max_total)

def template_batch_report(templates,entries,**limits):
    rows=template_batch_preflight(templates,entries,**limits)
    return {'count':len(rows),'subject_bytes':sum(len(v['subject'].encode()) for v in rows),'body_bytes':sum(len(v['body'].encode()) for v in rows)}

def template_require_names(templates,names):
    rows=template_registry(templates)
    if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(k,str) or k not in rows for k in names): raise ValueError('Unknown templates')
    return {k:rows[k] for k in dict.fromkeys(names)}

def template_registry_digest(templates):
    import hashlib,json
    rows=template_registry(templates)
    return hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def template_require_registry_digest(templates,expected):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected) or not hmac.compare_digest(template_registry_digest(templates),expected): raise ValueError('Registry mismatch')
    return template_registry(templates)
