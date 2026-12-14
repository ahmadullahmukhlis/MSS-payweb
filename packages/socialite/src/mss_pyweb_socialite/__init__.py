"""Public companion interface backed by the matching core framework."""
from pyweb.social import SocialConfig, SocialLogin, SocialAttempt, SocialIdentity
from pyweb.social_discord import DiscordSocialLogin
__all__ = ["SocialConfig","SocialLogin","SocialAttempt","SocialIdentity","DiscordSocialLogin"]
