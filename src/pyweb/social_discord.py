"""Discord authorization-code provider using the existing state/PKCE workflow."""
import re
from .social import SocialLogin

class DiscordSocialLogin(SocialLogin):
    endpoints={**SocialLogin.endpoints,
        "discord":("https://discord.com/oauth2/authorize",
                   "https://discord.com/api/oauth2/token","identify email")}

    def profile(self,provider,conf,code,verifier,nonce):
        if provider!="discord":
            return super().profile(provider,conf,code,verifier,nonce)
        reply=self.http.post(self.endpoints["discord"][1],data={
            "client_id":conf.client_id,"client_secret":conf.client_secret,
            "code":code,"code_verifier":verifier,"redirect_uri":conf.callback,
            "grant_type":"authorization_code"},headers={"Accept":"application/json"},
            follow_redirects=False)
        reply.raise_for_status()
        token=reply.json()
        access=token.get("access_token")
        if str(token.get("token_type","")).lower()!="bearer" or not isinstance(access,str) or not re.fullmatch(r"[A-Za-z0-9._~-]{1,4096}",access):
            raise ValueError("Invalid access token")
        profile=self.http.get("https://discord.com/api/v10/users/@me",
            headers={"Authorization":"Bearer "+access,"Accept":"application/json"},
            follow_redirects=False)
        profile.raise_for_status()
        user=profile.json()
        subject,email=user.get("id"),user.get("email")
        if user.get("verified") is not True or not isinstance(subject,str) or not re.fullmatch(r"[0-9]{1,32}",subject):
            raise ValueError("Unverified Discord profile")
        if not isinstance(email,str) or not 3<=len(email)<=254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
            raise ValueError("Invalid email")
        return subject,email.casefold()
