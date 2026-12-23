import logging,re

_BEARER=re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_BASIC=re.compile(r"(?i)\bBasic\s+[A-Za-z0-9+/=]+")
_COOKIE=re.compile(r"(?im)(\b(?:Set-Cookie|Cookie)\s*:\s*)[^\r\n]*")

class CredentialFilter(logging.Filter):
    def __init__(self,name="",*,redact_basic=False,redact_cookies=False):
        super().__init__(name)
        if type(redact_basic) is not bool or type(redact_cookies) is not bool:raise ValueError("Invalid credential filter policy")
        self.redact_basic=redact_basic
        self.redact_cookies=redact_cookies
    def filter(self,record):
        if not super().filter(record):return False
        message=record.getMessage()
        message=_BEARER.sub("Bearer [REDACTED]",message)
        if self.redact_basic:message=_BASIC.sub("Basic [REDACTED]",message)
        if self.redact_cookies:message=_COOKIE.sub(lambda m:m.group(1)+"[REDACTED]",message)
        record.msg=message
        record.args=()
        return True

def redact_credential_text(message,*,basic=True,cookies=True):
    if not isinstance(message,str) or type(basic) is not bool or type(cookies) is not bool: raise ValueError("Invalid redaction input")
    message=_BEARER.sub("Bearer [REDACTED]",message)
    if basic: message=_BASIC.sub("Basic [REDACTED]",message)
    if cookies: message=_COOKIE.sub(lambda m:m.group(1)+"[REDACTED]",message)
    return message

def credential_field_name(name):
    if not isinstance(name,str): raise TypeError("Expected field name")
    key=re.sub(r"[^a-z0-9]","",name.lower())
    return key in {"authorization","proxyauthorization","cookie","setcookie","password","passwd","accesstoken","refreshtoken","token","apikey","secret","clientsecret","privatekey","sessionid","credential"}

def redact_log_data(value,*,maximum_depth=10,maximum_items=1000):
    if type(maximum_depth) is not int or not 0<=maximum_depth<=32 or type(maximum_items) is not int or not 1<=maximum_items<=10000: raise ValueError("Invalid budget")
    remaining=maximum_items
    def walk(v,depth):
        nonlocal remaining
        remaining-=1
        if remaining<0 or depth>maximum_depth: return "[TRUNCATED]"
        if isinstance(v,dict):
            result={}
            for k,x in v.items():
                if remaining<=0: break
                if not isinstance(k,str): continue
                if credential_field_name(k): remaining-=1;result[k]="[REDACTED]"
                else: result[k]=walk(x,depth+1)
            return result
        if isinstance(v,(list,tuple)):
            result=[]
            for x in v:
                if remaining<=0: break
                result.append(walk(x,depth+1))
            return result
        if isinstance(v,str): return redact_credential_text(v[:8192])
        if v is None or type(v) in (bool,int,float): return v
        return "[UNSUPPORTED]"
    return walk(value,0)

def redact_log_headers(headers):
    if not isinstance(headers,dict) or len(headers)>100 or any(not isinstance(k,str) or not isinstance(v,str) for k,v in headers.items()): raise ValueError("Invalid header mapping")
    return {k:"[REDACTED]" if credential_field_name(k) else redact_credential_text(v) for k,v in headers.items()}

def safe_log_message(record):
    if not isinstance(record,logging.LogRecord): raise TypeError("Expected log record")
    return redact_credential_text(record.getMessage())

def structured_log_filter(*,fields=()):
    if not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(k,str) or not k or k in {"msg","args","exc_info","exc_text","stack_info"} for k in fields): raise ValueError("Invalid field selection")
    class Filter(logging.Filter):
        def filter(self,record):
            record.msg=safe_log_message(record);record.args=()
            for key in fields:
                if hasattr(record,key): setattr(record,key,"[REDACTED]" if credential_field_name(key) else redact_log_data(getattr(record,key)))
            return True
    return Filter()

def install_credential_filter(logger,*,fields=()):
    if not isinstance(logger,logging.Logger): raise TypeError("Expected logger")
    f=structured_log_filter(fields=fields)
    logger.addFilter(f)
    return f

def credential_filter_scope(logger,*,fields=()):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        f=install_credential_filter(logger,fields=fields)
        try: yield f
        finally: logger.removeFilter(f)
    return scope()

def safe_log_json(data,**limits):
    import json
    return json.dumps(redact_log_data(data,**limits),ensure_ascii=False,allow_nan=False,separators=(",",":"))

def log_redaction_report(value,**limits):
    result=redact_log_data(value,**limits)
    return {"data":result,"changed":result!=value}
