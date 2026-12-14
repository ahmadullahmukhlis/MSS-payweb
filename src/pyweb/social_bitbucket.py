"""Bitbucket Cloud confidential OAuth user profile adapter."""
import re,uuid
from .social_gitlab import GitLabLogin
class BitbucketLogin(GitLabLogin):
    endpoints={**GitLabLogin.endpoints,"bitbucket":("https://bitbucket.org/site/oauth2/authorize","https://bitbucket.org/site/oauth2/access_token","account email")}
    def profile(self,provider,conf,code,verifier,nonce):
        if provider!="bitbucket":
            return super().profile(provider,conf,code,verifier,nonce)
        response=self.http.post(self.endpoints[provider][1],data={"grant_type":"authorization_code","code":code,"redirect_uri":conf.callback,"code_verifier":verifier},auth=(conf.client_id,conf.client_secret),headers={"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status();data=response.json()
        if not isinstance(data,dict):raise ValueError("Invalid token response")
        access=data.get("access_token")
        if str(data.get("token_type","")).lower()!="bearer" or not isinstance(access,str) or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,4096}={0,2}",access):raise ValueError("Invalid bearer token")
        headers={"Authorization":"Bearer "+access,"Accept":"application/json"}
        response=self.http.get("https://api.bitbucket.org/2.0/user",headers=headers,follow_redirects=False)
        response.raise_for_status();profile=response.json()
        if not isinstance(profile,dict) or not isinstance(profile.get("uuid"),str):raise ValueError("Invalid user")
        subject=str(uuid.UUID(profile["uuid"]))
        response=self.http.get("https://api.bitbucket.org/2.0/user/emails",params={"pagelen":100},headers=headers,follow_redirects=False)
        response.raise_for_status();page=response.json()
        if not isinstance(page,dict) or page.get("next") or not isinstance(page.get("values"),list) or len(page["values"])>100:raise ValueError("Incomplete email list")
        primary=[r.get("email") for r in page["values"] if isinstance(r,dict) and r.get("is_primary") is True and r.get("is_confirmed") is True]
        if len(primary)!=1 or not isinstance(primary[0],str) or len(primary[0])>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",primary[0]):raise ValueError("Confirmed primary email required")
        return subject,primary[0].casefold()
