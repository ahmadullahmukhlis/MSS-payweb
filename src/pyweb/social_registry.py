"""One opt-in browser-bound social login router for the supported providers."""
import re
from types import MappingProxyType
from .social import SocialConfig, SocialLogin
from .social_discord import DiscordSocialLogin
from .social_gitlab import GitLabLogin
from .social_linkedin import LinkedInLogin
from .social_bitbucket import BitbucketLogin
from .social_x import XLogin
from .social_facebook import FacebookLogin
from .social_slack import SlackLogin

_DRIVERS = MappingProxyType({
    "discord": DiscordSocialLogin,
    "gitlab": GitLabLogin,
    "linkedin-openid": LinkedInLogin,
    "bitbucket": BitbucketLogin,
    "x": XLogin,
    "slack-openid": SlackLogin,
    "facebook": FacebookLogin,
})

class Socialite(SocialLogin):
    """Configure exactly the providers enabled by the application."""
    nonce_providers = SlackLogin.nonce_providers
    non_pkce_providers = SlackLogin.non_pkce_providers

    def __init__(self, auth, providers, *, graph_version=None, verify_email=None, http=None):
        if not isinstance(providers, dict) or not providers:
            raise ValueError("At least one provider configuration required")
        endpoints = dict(SocialLogin.endpoints)
        for name, driver in _DRIVERS.items():
            if name != "facebook":
                endpoints[name] = driver.endpoints[name]
        if "facebook" in providers:
            if not isinstance(graph_version, str) or not re.fullmatch(r"v[1-9][0-9]{0,2}\.0", graph_version):
                raise ValueError("Pin a reviewed Graph API version")
            if not callable(verify_email):
                raise TypeError("Independent email verification policy required")
            self.graph_version, self.verify_email = graph_version, verify_email
            endpoints["facebook"] = (
                f"https://www.facebook.com/{graph_version}/dialog/oauth",
                f"https://graph.facebook.com/{graph_version}/oauth/access_token",
                "email")
        if any(name not in endpoints or not isinstance(config, SocialConfig)
               for name, config in providers.items()):
            raise ValueError("Invalid provider configuration")
        self.endpoints = MappingProxyType({name: endpoints[name] for name in providers})
        self._owns_http = http is None
        super().__init__(auth, providers, http=http)

    def profile(self, provider, conf, code, verifier, nonce):
        if provider not in self.providers or conf is not self.providers[provider]:
            raise ValueError("Provider not enabled")
        driver = _DRIVERS.get(provider)
        if driver is None:
            return super().profile(provider, conf, code, verifier, nonce)
        # Dispatch the exact driver's branch; no fallback to another provider.
        return driver.profile(self, provider, conf, code, verifier, nonce)

    def close(self):
        if self._owns_http:
            self.http.close()
