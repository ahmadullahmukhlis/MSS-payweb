# Combined social providers

GitLabLogin now inherits DiscordSocialLogin, allowing applications to configure Google, GitHub, Discord and GitLab simultaneously. GitLab continues to use its numeric account identifier to preserve identity compatibility. Malformed provider replies and non-Bearer tokens are rejected. The existing confirmed-account email check remains in place; live GitLab verification is required before production. This is not full Socialite parity.
