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


def signed_manifest(signer,rows):
    from copy import deepcopy
    snapshot=deepcopy(rows)
    return {'manifest':snapshot,'signature':signer.sign(snapshot)}


def open_signed_manifest(signer,document):
    from copy import deepcopy
    if not isinstance(document,dict) or set(document)!={'manifest','signature'}: raise ValueError('Invalid signed manifest')
    rows=deepcopy(document['manifest'])
    if not signer.verify(rows,document['signature']): raise ValueError('Manifest authentication failed')
    return rows


def encode_signed_manifest(signer,rows):
    return json.dumps(signed_manifest(signer,rows),sort_keys=True,separators=(',',':')).encode()


def decode_signed_manifest(signer,data,*,maximum=2097152):
    if type(maximum) is not int or not 1<=maximum<=16777216 or not isinstance(data,bytes) or len(data)>maximum: raise ValueError('Invalid manifest budget')
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('Duplicate manifest key')
            result[k]=v
        return result
    return open_signed_manifest(signer,json.loads(data,object_pairs_hook=pairs))


def rotate_manifest_signer(previous,current,document):
    return signed_manifest(current,open_signed_manifest(previous,document))


def signed_manifest_subset(signer,document,names):
    rows=open_signed_manifest(signer,document)
    if not isinstance(names,(list,tuple)) or len(names)>1000 or len(set(names))!=len(names) or not set(names)<=rows.keys(): raise ValueError('Invalid selection')
    return signed_manifest(signer,{k:rows[k] for k in names})


def merge_signed_manifests(signer,*documents):
    if not 1<=len(documents)<=32: raise ValueError('Invalid document count')
    rows={}
    for document in documents:
        values=open_signed_manifest(signer,document)
        if rows.keys()&values.keys(): raise ValueError('Manifest collision')
        rows.update(values)
    return signed_manifest(signer,rows)


def signed_manifest_delta(signer,before,after):
    from .storage_manifest_delta_report import manifest_delta
    return manifest_delta(open_signed_manifest(signer,before),open_signed_manifest(signer,after))


def verify_manifest_storage(signer,storage,document,*,max_bytes=104857600):
    rows=open_signed_manifest(signer,document)
    return manifest(storage,tuple(rows),max_bytes=max_bytes)==rows


def signed_manifest_report(signer,document):
    rows=open_signed_manifest(signer,document)
    return {'scope':signer.scope,'objects':len(rows),'bytes':sum(v['size'] for v in rows.values())}
