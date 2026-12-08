import time
from urllib.parse import urlsplit

class ClaimsPolicy:
    def __init__(self,issuer,client_id,*,clock=time.time,leeway=30):
        parts=urlsplit(issuer)
        if parts.scheme!="https" or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:raise ValueError("Invalid issuer")
        if not isinstance(client_id,str) or not client_id or type(leeway) is not int or not 0<=leeway<=120:raise ValueError("Invalid client policy")
        self.issuer,self.client_id,self.clock,self.leeway=issuer,client_id,clock,leeway
    def discovery_url(self):
        return self.issuer.rstrip("/")+"/.well-known/openid-configuration"
    def validate(self,claims,*,nonce):
        if claims.get("iss")!=self.issuer or not isinstance(nonce,str) or not nonce or claims.get("nonce")!=nonce:raise ValueError("Issuer or nonce mismatch")
        aud=claims.get("aud")
        aud=[aud] if isinstance(aud,str) else aud
        if not isinstance(aud,list) or self.client_id not in aud or any(not isinstance(x,str) for x in aud):raise ValueError("Invalid audience")
        if (len(aud)>1 or "azp" in claims) and claims.get("azp")!=self.client_id:raise ValueError("Invalid authorized party")
        now=self.clock()
        for key in ("exp","iat"):
            if type(claims.get(key)) is not int:raise ValueError("Invalid token timestamp")
        if claims["exp"]<=now-self.leeway or claims["iat"]>now+self.leeway or claims["iat"]>=claims["exp"]:raise ValueError("Expired or invalid token")
        if "nbf" in claims and (type(claims["nbf"]) is not int or claims["nbf"]>now+self.leeway):raise ValueError("Token not active")
        subject=claims.get("sub")
        if not isinstance(subject,str) or not subject:raise ValueError("Invalid subject")
        return subject
