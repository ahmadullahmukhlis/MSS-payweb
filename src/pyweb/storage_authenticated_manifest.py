"""HMAC-authenticated manifests with explicit application scope and bounded metadata."""
import hashlib
import hmac
import json
import re
from .storage_checksum_manifest import manifest

class ManifestSigner:
    def __init__(self,key,*,scope):
        if not isinstance(key,bytes) or len(key)<32 or not isinstance(scope,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",scope):
            raise ValueError("Invalid manifest signer")
        self._key,self.scope=key,scope
    def _payload(self,rows):
        if not isinstance(rows,dict) or len(rows)>1000:
            raise ValueError("Invalid manifest inventory")
        for name,row in rows.items():
            if not isinstance(name,str) or not 1<=len(name)<=1024 or any(ord(c)<32 or ord(c)==127 for c in name) or not isinstance(row,dict) or set(row)!={"size","sha256"} or type(row["size"]) is not int or not 0<=row["size"]<=2**63-1 or not isinstance(row["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",row["sha256"]):
                raise ValueError("Invalid manifest metadata")
        return json.dumps(["pyweb:storage-manifest:v1",self.scope,rows],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
    def sign(self,rows):
        return hmac.new(self._key,self._payload(rows),hashlib.sha256).hexdigest()
    def verify(self,rows,signature):
        if not isinstance(signature,str) or not re.fullmatch(r"[a-f0-9]{64}",signature):
            return False
        try: expected=self.sign(rows)
        except (ValueError,TypeError): return False
        return hmac.compare_digest(expected,signature)
    def capture(self,storage,names,*,max_bytes=104857600):
        rows=manifest(storage,names,max_bytes=max_bytes)
        return {"manifest":rows,"signature":self.sign(rows)}
