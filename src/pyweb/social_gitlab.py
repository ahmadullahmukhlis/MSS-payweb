"""GitLab.com OAuth client with explicit verified primary identity requirements."""
import re
from .social_discord import DiscordSocialLogin
class GitLabLogin(DiscordSocialLogin):
    endpoints={**DiscordSocialLogin.endpoints,"gitlab":("https://gitlab.com/oauth/authorize","https://gitlab.com/oauth/token","read_user")}
    def profile(self,provider,conf,code,verifier,nonce):
        if provider!="gitlab":return super().profile(provider,conf,code,verifier,nonce)
        response=self.http.post(self.endpoints["gitlab"][1],data={"client_id":conf.client_id,"client_secret":conf.client_secret,
            "code":code,"code_verifier":verifier,"redirect_uri":conf.callback,"grant_type":"authorization_code"},headers={"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status();data=response.json()
        if not isinstance(data,dict) or str(data.get("token_type","")).lower()!="bearer":raise ValueError("Invalid token response")
        token=data.get("access_token")
        if not isinstance(token,str) or not 1<=len(token)<=4096 or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,4096}={0,2}",token):raise ValueError("Invalid access token")
        response=self.http.get("https://gitlab.com/api/v4/user",headers={"Authorization":"Bearer "+token,"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status();row=response.json()
        if not isinstance(row,dict):raise ValueError("Invalid profile")
        identity,email=row.get("id"),row.get("email")
        # GitLab profile email alone does not establish a verified address.
        if row.get("state")!="active" or not isinstance(row.get("confirmed_at"),str) or not row["confirmed_at"]:
            raise ValueError("Unconfirmed or unavailable profile")
        if type(identity) is not int or identity<=0 or not isinstance(email,str) or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise ValueError("Invalid profile")
        if email.casefold().endswith("@users.noreply.gitlab.com"):raise ValueError("Private relay address unavailable")
        return str(identity),email.casefold()
