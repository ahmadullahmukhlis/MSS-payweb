from .reactive import Components
from fastapi import HTTPException
class BoundedComponents(Components):
    def __init__(self,*args,max_html_bytes=262144,**kwargs):
        if type(max_html_bytes) is not int or not 1<=max_html_bytes<=4194304:raise ValueError("Invalid HTML budget")
        super().__init__(*args,**kwargs)
        self.max_html_bytes=max_html_bytes
    def register(self,name,template,load,actions):
        super().register(name,template,load,actions)
        compiled,loader,handlers=self.components[name]
        limit=self.max_html_bytes
        class BoundedTemplate:
            def render(self,**data):
                html=compiled.render(**data)
                if len(html.encode("utf-8"))>limit:raise HTTPException(500,"Component output exceeds budget",headers={"Cache-Control":"no-store"})
                return html
        self.components[name]=(BoundedTemplate(),loader,handlers)

def validate_html_budget(maximum):
    if type(maximum) is not int or not 1<=maximum<=4194304: raise ValueError('Invalid HTML budget')
    return maximum

def html_byte_size(html):
    if not isinstance(html,str): raise TypeError('Expected HTML text')
    return len(html.encode('utf-8'))

def require_html_budget(html,maximum):
    if html_byte_size(html)>validate_html_budget(maximum): raise HTTPException(500,'Component output exceeds budget',headers={'Cache-Control':'no-store'})
    return html

def html_budget_report(html,maximum):
    maximum=validate_html_budget(maximum);size=html_byte_size(html)
    return {'bytes':size,'maximum':maximum,'remaining':max(0,maximum-size),'exceeded':size>maximum}

def render_checked(template,data,*,maximum):
    if not isinstance(data,dict) or not callable(getattr(template,'render',None)): raise ValueError('Invalid render')
    validate_html_budget(maximum)
    return require_html_budget(template.render(**data),maximum)

def render_checked_chunks(chunks,*,maximum):
    from itertools import islice
    maximum=validate_html_budget(maximum);parts=[];total=0
    for part in islice(chunks,100001):
        if len(parts)>=100000: raise ValueError('Chunk budget exceeded')
        total+=html_byte_size(part)
        if total>maximum: raise HTTPException(500,'Component output exceeds budget',headers={'Cache-Control':'no-store'})
        parts.append(part)
    return ''.join(parts)

def render_generator_checked(template,data,*,maximum):
    if not isinstance(data,dict) or not callable(getattr(template,'generate',None)): raise ValueError('Invalid template generator')
    return render_checked_chunks(template.generate(**data),maximum=maximum)

def render_digest(html,*,maximum):
    import hashlib
    return hashlib.sha256(require_html_budget(html,maximum).encode()).hexdigest()

def render_budget_policy(default,overrides):
    validate_html_budget(default)
    if not isinstance(overrides,dict) or len(overrides)>1000 or any(not isinstance(k,str) or not k for k in overrides): raise ValueError('Invalid overrides')
    return {'default':default,'overrides':{k:validate_html_budget(v) for k,v in overrides.items()}}

def render_named_checked(name,template,data,policy):
    if not isinstance(policy,dict) or set(policy)!={'default','overrides'} or not isinstance(name,str) or not name: raise ValueError('Invalid render policy')
    p=render_budget_policy(**policy)
    return render_checked(template,data,maximum=p['overrides'].get(name,p['default']))
