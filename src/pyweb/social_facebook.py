"""Facebook Login adapter with explicit application-owned email proof."""
import hmac,hashlib,re
from .social import SocialLogin

class FacebookLogin(SocialLogin):
    def __init__(self,auth,providers,*,graph_version,verify_email,http=None):
        if not isinstance(graph_version,str) or not re.fullmatch(r"v[1-9][0-9]{0,2}\.0",graph_version):raise ValueError("Pin a reviewed Graph API version")
        if not callable(verify_email):raise TypeError("Independent email verification policy required")
        self.graph_version=graph_version
        self.verify_email=verify_email
        self.endpoints={**SocialLogin.endpoints,"facebook":(
            f"https://www.facebook.com/{graph_version}/dialog/oauth",
            f"https://graph.facebook.com/{graph_version}/oauth/access_token","email")}
        super().__init__(auth,providers,http=http)

    def profile(self,provider,conf,code,verifier,nonce):
        if provider!="facebook":return super().profile(provider,conf,code,verifier,nonce)
        response=self.http.post(self.endpoints["facebook"][1],
            data={"client_id":conf.client_id,"client_secret":conf.client_secret,"redirect_uri":conf.callback,"code":code,"grant_type":"authorization_code","code_verifier":verifier},
            headers={"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status();row=response.json()
        if not isinstance(row,dict):raise ValueError("Invalid token response")
        token=row.get("access_token")
        if str(row.get("token_type","")).lower()!="bearer" or not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9._~+/-]{1,4096}={0,2}",token):raise ValueError("Invalid bearer token")
        proof=hmac.new(conf.client_secret.encode(),token.encode(),hashlib.sha256).hexdigest()
        response=self.http.get(f"https://graph.facebook.com/{self.graph_version}/me",
            params={"fields":"id,email","appsecret_proof":proof},headers={"Authorization":"Bearer "+token,"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status();row=response.json()
        if not isinstance(row,dict) or row.get("error"):raise ValueError("Invalid profile")
        subject,email=row.get("id"),row.get("email")
        if not isinstance(subject,str) or not re.fullmatch(r"[0-9]{1,64}",subject) or not isinstance(email,str) or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise ValueError("Invalid profile")
        email=email.casefold()
        if self.verify_email(subject,email) is not True:raise ValueError("Independent mailbox verification required")
        return subject,email
