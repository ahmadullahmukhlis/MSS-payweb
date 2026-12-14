"""Confidential Slack OpenID Connect sign-in with signed, nonce-bound ID tokens."""
import hmac,re
import jwt
from .social import SocialLogin

class SlackLogin(SocialLogin):
    endpoints={**SocialLogin.endpoints,"slack-openid":("https://slack.com/openid/connect/authorize","https://slack.com/api/openid.connect.token","openid email profile")}
    nonce_providers=SocialLogin.nonce_providers|{"slack-openid"}
    # Slack's published OIDC discovery documents confidential clients but no PKCE methods.
    non_pkce_providers=SocialLogin.non_pkce_providers|{"slack-openid"}

    def profile(self,provider,conf,code,verifier,nonce):
        if provider!="slack-openid":
            return super().profile(provider,conf,code,verifier,nonce)
        response=self.http.post(self.endpoints[provider][1],data={
            "grant_type":"authorization_code","code":code,"redirect_uri":conf.callback,
            "client_id":conf.client_id,"client_secret":conf.client_secret},
            headers={"Accept":"application/json"},follow_redirects=False)
        response.raise_for_status()
        row=response.json()
        if not isinstance(row,dict) or row.get("ok") is not True:raise ValueError("Invalid Slack token response")
        token=row.get("id_token")
        if not isinstance(token,str) or len(token)>16384:raise ValueError("Invalid identity token")
        header=jwt.get_unverified_header(token)
        kid=header.get("kid")
        if header.get("alg")!="RS256" or not isinstance(kid,str) or not 1<=len(kid)<=256:raise ValueError("Invalid signing key")
        keys=self.http.get("https://slack.com/openid/connect/keys",headers={"Accept":"application/json"},follow_redirects=False)
        keys.raise_for_status()
        data=keys.json()
        if not isinstance(data,dict) or not isinstance(data.get("keys"),list) or len(data["keys"])>64:raise ValueError("Invalid signing keys")
        matches=[k for k in data["keys"] if isinstance(k,dict) and k.get("kid")==kid and k.get("kty")=="RSA" and k.get("alg","RS256")=="RS256" and k.get("use","sig")=="sig"]
        if len(matches)!=1:raise ValueError("Unknown signing key")
        claims=jwt.decode(token,jwt.PyJWK.from_dict(matches[0],algorithm="RS256").key,algorithms=["RS256"],
            issuer="https://slack.com",audience=conf.client_id,options={"require":["iss","sub","aud","exp","iat","nonce"]})
        if not isinstance(nonce,str) or not nonce or not isinstance(claims["nonce"],str) or not hmac.compare_digest(claims["nonce"],nonce):raise ValueError("Invalid nonce")
        if (isinstance(claims["aud"],list) and len(claims["aud"])>1 or "azp" in claims) and claims.get("azp")!=conf.client_id:raise ValueError("Invalid authorized party")
        subject,team,email=claims["sub"],claims.get("https://slack.com/team_id"),claims.get("email")
        if not isinstance(subject,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",subject) or not isinstance(team,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",team):raise ValueError("Invalid Slack identity")
        if claims.get("email_verified") is not True or not isinstance(email,str) or len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise ValueError("Verified email required")
        return team+":"+subject,email.casefold()
