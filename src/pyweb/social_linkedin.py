"""LinkedIn sign-in adapter using the provider's fixed userinfo endpoint."""
import re
from .social_gitlab import GitLabLogin
class LinkedInLogin(GitLabLogin):
    endpoints={**GitLabLogin.endpoints,"linkedin-openid":("https://www.linkedin.com/oauth/v2/authorization","https://www.linkedin.com/oauth/v2/accessToken","openid profile email")}
    def profile(self,provider,conf,code,verifier,nonce):
        if provider!="linkedin-openid":
            return super().profile(provider,conf,code,verifier,nonce)
        response=self.http.post(self.endpoints[provider][1],data={"grant_type":"authorization_code","code":code,"redirect_uri":conf.callback,"client_id":conf.client_id,"client_secret":conf.client_secret,"code_verifier":verifier},headers={"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status()
        token=response.json()
        if not isinstance(token,dict):raise ValueError("Invalid token response")
        access=token.get("access_token")
        if not isinstance(access,str) or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,4096}={0,2}",access):raise ValueError("Invalid access token")
        if "token_type" in token and str(token["token_type"]).lower()!="bearer":raise ValueError("Invalid token type")
        response=self.http.get("https://api.linkedin.com/v2/userinfo",headers={"Authorization":"Bearer "+access,"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status()
        row=response.json()
        if not isinstance(row,dict):raise ValueError("Invalid userinfo")
        subject,email=row.get("sub"),row.get("email")
        if not isinstance(subject,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,255}",subject) or row.get("email_verified") is not True:
            raise ValueError("Verified email required")
        if not isinstance(email,str) or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise ValueError("Invalid email")
        return subject,email.casefold()
