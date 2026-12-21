import hashlib
import secrets
from contextvars import ContextVar

sampled=ContextVar("pyweb_diagnostic_sampled",default=False)

class DiagnosticSampling:
    def __init__(self,app,*,rate=.1,always_paths=()):
        if not 0<=rate<=1: raise ValueError("Invalid sample rate")
        self.app,self.rate,self.always_paths=app,rate,frozenset(always_paths)
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        # Server-generated randomness avoids client-controlled sampling.
        identifier=secrets.token_bytes(16)
        value=int.from_bytes(hashlib.sha256(identifier).digest()[:8],"big")/2**64
        token=sampled.set(scope["path"] in self.always_paths or value<self.rate)
        try: return await self.app(scope,receive,send)
        finally: sampled.reset(token)


def validate_sample_rate(rate):
    import math
    if type(rate) not in (int,float) or not math.isfinite(rate) or not 0<=rate<=1: raise ValueError('Invalid sample rate')
    return float(rate)


def sample_identifier(identifier,rate):
    rate=validate_sample_rate(rate)
    if not isinstance(identifier,bytes) or not 1<=len(identifier)<=1024: raise ValueError('Invalid identifier')
    return int.from_bytes(hashlib.sha256(identifier).digest()[:8],'big')<int(rate*2**64)


def sampling_paths(paths,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000 or isinstance(paths,str): raise ValueError('Invalid path policy')
    rows=tuple(islice(paths,maximum+1))
    if len(rows)>maximum or any(not isinstance(p,str) or not p.startswith('/') or len(p)>2048 or any(ord(c)<32 or ord(c)==127 for c in p) for p in rows): raise ValueError('Invalid paths')
    return frozenset(rows)


def sampling_decision(path,identifier,*,rate=.1,always_paths=()):
    paths=sampling_paths(always_paths);rate=validate_sample_rate(rate)
    if not isinstance(path,str): raise ValueError('Invalid path')
    return path in paths or sample_identifier(identifier,rate)


def is_sampled():
    return sampled.get() is True


def sampling_context(enabled):
    from contextlib import contextmanager
    if type(enabled) is not bool: raise ValueError('Expected boolean')
    @contextmanager
    def scope():
        token=sampled.set(enabled)
        try: yield enabled
        finally: sampled.reset(token)
    return scope()


def sampling_callback(callback):
    if not callable(callback): raise TypeError('Callback required')
    def run(*args,**kwargs):
        if is_sampled(): return callback(*args,**kwargs)
    return run


def sample_count(identifiers,rate,*,maximum=10000):
    from itertools import islice
    validate_sample_rate(rate)
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError('Invalid maximum')
    rows=tuple(islice(identifiers,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many identifiers')
    return sum(sample_identifier(v,rate) for v in rows)


def sample_report(identifiers,rate,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError('Invalid maximum')
    rows=tuple(islice(identifiers,maximum+1));count=sample_count(rows,rate,maximum=maximum)
    return {'total':len(rows),'sampled':count,'excluded':len(rows)-count}


def configured_sampling(app,*,rate=.1,always_paths=()):
    return DiagnosticSampling(app,rate=validate_sample_rate(rate),always_paths=sampling_paths(always_paths))

