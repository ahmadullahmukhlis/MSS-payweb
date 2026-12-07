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
