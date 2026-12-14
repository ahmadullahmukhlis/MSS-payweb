# Add opt-in Discord OAuth provider with verified email

Instantiate DiscordSocialLogin in place of SocialLogin and supply a discord SocialConfig. The inherited browser-bound state, code challenge, account linking restrictions, MFA checks and session creation remain in force. The Discord profile adapter requires a verified email and fixed trusted provider endpoints. Register exact callback URLs and verify your Discord application configuration supports the inherited confidential-client PKCE flow. Mocked provider tests are included; live OAuth verification remains required.
