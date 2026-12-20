import re,json
from pyweb.security import Encryption

class EncryptedRecords:
    def __init__(self,encryption,*,purpose,max_bytes=65536):
        if not isinstance(encryption,Encryption):raise TypeError("Encryption required")
        if not isinstance(purpose,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",purpose) or type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid record policy")
        self.encryption,self.purpose,self.max_bytes=encryption,purpose,max_bytes
    def seal(self,value):
        raw=json.dumps({"purpose":self.purpose,"value":value},ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
        if len(raw)>self.max_bytes:raise ValueError("Record too large")
        return self.encryption.encrypt(raw)
    def open(self,token,*,ttl=None):
        if not isinstance(token,str) or len(token)>2*self.max_bytes+256:raise ValueError("Invalid record")
        if ttl is not None and (type(ttl) is not int or not 1<=ttl<=31536000):raise ValueError("Invalid lifetime")
        raw=self.encryption.decrypt(token,ttl=ttl)
        if len(raw)>self.max_bytes:raise ValueError("Record too large")
        result=json.loads(raw)
        if not isinstance(result,dict) or set(result)!={"purpose","value"} or result["purpose"]!=self.purpose:raise ValueError("Invalid record purpose")
        return result["value"]
