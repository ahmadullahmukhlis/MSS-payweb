"""Public companion interface backed by the matching core framework."""
from pyweb.social import SocialConfig, SocialLogin, SocialAttempt, SocialIdentity
from pyweb.social_discord import DiscordSocialLogin
__all__ = ["SocialConfig","SocialLogin","SocialAttempt","SocialIdentity","DiscordSocialLogin"]
from pyweb.social_gitlab import GitLabLogin
from pyweb.social_linkedin import LinkedInLogin
from pyweb.social_bitbucket import BitbucketLogin
from pyweb.social_x import XLogin
from pyweb.social_facebook import FacebookLogin
from pyweb.social_slack import SlackLogin
from pyweb.social_registry import Socialite
from pyweb.social_identity_inventory import identity_router, linked_providers
from pyweb.social_retention import prune_social_attempts
__all__ += ["GitLabLogin","LinkedInLogin","BitbucketLogin","XLogin","FacebookLogin","SlackLogin","Socialite","identity_router","linked_providers","prune_social_attempts"]
