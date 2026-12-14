"""X OAuth 2.0 confidential-client sign-in; no OAuth 1.0a fallback."""
import re
from .social import SocialLogin

class XLogin(SocialLogin):
    endpoints={**SocialLogin.endpoints,"x":("https://x.com/i/oauth2/authorize","https://api.x.com/2/oauth2/token","tweet.read users.read users.email")}
    def profile(self,provider,conf,code,verifier,nonce):
        if provider!="x":return super().profile(provider,conf,code,verifier,nonce)
        response=self.http.post(self.endpoints["x"][1],auth=(conf.client_id,conf.client_secret),
            data={"grant_type":"authorization_code","code":code,"redirect_uri":conf.callback,"code_verifier":verifier},
            headers={"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status();row=response.json()
        if not isinstance(row,dict):raise ValueError("Invalid token response")
        token=row.get("access_token")
        if str(row.get("token_type","")).lower()!="bearer" or not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,4096}={0,2}",token):raise ValueError("Invalid bearer token")
        response=self.http.get("https://api.x.com/2/users/me",params={"user.fields":"confirmed_email"},
            headers={"Authorization":"Bearer "+token,"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status();row=response.json()
        if not isinstance(row,dict) or row.get("errors") or not isinstance(row.get("data"),dict):raise ValueError("Invalid user response")
        subject,email=row["data"].get("id"),row["data"].get("confirmed_email")
        if not isinstance(subject,str) or not re.fullmatch(r"[0-9]{1,32}",subject):raise ValueError("Invalid X identity")
        if not isinstance(email,str) or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise ValueError("Confirmed email required")
        return subject,email.casefold()
