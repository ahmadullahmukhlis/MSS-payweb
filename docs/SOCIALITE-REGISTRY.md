# Socialite registry

Import Socialite and SocialConfig from mss_pyweb_socialite. Pass an explicit mapping of enabled providers and exact callback URLs. Supported provider keys: google, github, discord, gitlab, linkedin-openid, bitbucket, x, slack-openid and facebook. Facebook requires independent mailbox verification and a reviewed Graph API version. Mount exactly one registry.router. Close owned HTTP resources at application shutdown. No provider is automatically enabled; legacy Slack and Twitch, explicit account linking, live provider tests and CI remain outstanding.
