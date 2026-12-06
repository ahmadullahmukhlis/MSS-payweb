import time, threading, smtplib, json
from collections import defaultdict, deque
from pathlib import Path
from email.message import EmailMessage
from fastapi import HTTPException
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.responses import HTMLResponse

class Cache:
    def __init__(self): self._data={}; self._lock=threading.RLock()
    def put(self,key,value,ttl=60):
        with self._lock: self._data[key]=(value,time.monotonic()+ttl)
    def get(self,key,default=None):
        with self._lock:
            value=self._data.get(key)
            if value and value[1]>time.monotonic(): return value[0]
            self._data.pop(key,None); return default
    def forget(self,key):
        with self._lock: self._data.pop(key,None)
    def clear(self):
        with self._lock: self._data.clear()
class RedisCache:
    def __init__(self,url,prefix='pyweb:'):
        import redis
        self.client=redis.Redis.from_url(url,decode_responses=True); self.prefix=prefix
    def put(self,key,value,ttl=60): self.client.set(self.prefix+key,json.dumps(value),ex=ttl)
    def get(self,key,default=None):
        raw=self.client.get(self.prefix+key); return json.loads(raw) if raw is not None else default
    def forget(self,key): self.client.delete(self.prefix+key)
class Events:
    def __init__(self): self._listeners=defaultdict(list)
    def listen(self,event,listener): self._listeners[event].append(listener)
    def dispatch(self,event,payload=None): return [fn(payload) for fn in self._listeners[event]]
class Gate:
    def __init__(self): self._rules={}
    def define(self,ability,callback): self._rules[ability]=callback
    def allows(self,ability,user,*args): return bool(ability in self._rules and self._rules[ability](user,*args))
    def authorize(self,ability,user,*args):
        if not self.allows(ability,user,*args): raise HTTPException(403,'Forbidden')
class RateLimiter:
    def __init__(self,limit,seconds,max_keys=10000): self.limit=limit; self.seconds=seconds; self.max_keys=max_keys; self.hits={}; self.lock=threading.Lock()
    def allow(self,key):
        with self.lock:
            now=time.monotonic()
            if key not in self.hits and len(self.hits)>=self.max_keys:
                self.hits={k:v for k,v in self.hits.items() if v and v[-1]>now-self.seconds}
                if len(self.hits)>=self.max_keys: return False
            q=self.hits.setdefault(key,deque())
            while q and q[0]<=now-self.seconds: q.popleft()
            if len(q)>=self.limit: return False
            q.append(now); return True
class Storage:
    def __init__(self,root): self.root=Path(root).resolve(); self.root.mkdir(parents=True,exist_ok=True)
    def path(self,name):
        p=(self.root/name).resolve()
        if p==self.root or not p.is_relative_to(self.root): raise ValueError('Invalid storage path')
        return p
    def put(self,name,data):
        p=self.path(name); p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
    def get(self,name): return self.path(name).read_bytes()
    def delete(self,name): self.path(name).unlink(missing_ok=True)
class S3Storage:
    def __init__(self,bucket,**options):
        import boto3
        self.client=boto3.client('s3',**options); self.bucket=bucket
    def put(self,name,data): self.client.put_object(Bucket=self.bucket,Key=name,Body=data)
    def get(self,name): return self.client.get_object(Bucket=self.bucket,Key=name)['Body'].read()
    def delete(self,name): self.client.delete_object(Bucket=self.bucket,Key=name)
class Scheduler:
    def __init__(self): self.jobs=[]
    def every(self,seconds,callback):
        if seconds<=0: raise ValueError('Interval must be positive')
        self.jobs.append([seconds,callback,0]); return callback
    def tick(self,now=None):
        now=time.monotonic() if now is None else now
        for job in self.jobs:
            if now>=job[2]: job[2]=now+job[0]; job[1]()
    def work(self):
        while True: self.tick(); time.sleep(1)
class Views:
    def __init__(self,root): self.env=Environment(loader=FileSystemLoader(root),autoescape=select_autoescape(['html','xml']))
    def render(self,name,**data): return HTMLResponse(self.env.get_template(name).render(**data))
class Mailer:
    def __init__(self,host,port=587,username=None,password=None,starttls=True): self.host=host; self.port=port; self.username=username; self.password=password; self.starttls=starttls
    def send(self,sender,to,subject,body):
        message=EmailMessage(); message['From']=sender; message['To']=to; message['Subject']=subject; message.set_content(body)
        with smtplib.SMTP(self.host,self.port,timeout=15) as smtp:
            if self.starttls:
                import ssl
                smtp.starttls(context=ssl.create_default_context())
            if self.username: smtp.login(self.username,self.password)
            smtp.send_message(message)
