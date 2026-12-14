# Slack OpenID Connect

Use SlackLogin and a slack-openid SocialConfig with the exact registered redirect URL. Register the OpenID scopes separately from bot permissions. The browser flow persists a random nonce and state; the callback verifies the Slack-issued RS256 ID token against a fixed JWKS endpoint, issuer, audience, expiry and nonce. Workspace and subject form the external identity. A verified email is mandatory.

Slack's discovery document does not advertise PKCE. This provider uses a confidential client secret, the existing single-use browser-bound state and a signed nonce instead. Google and other existing provider PKCE behavior is unchanged. Never use a public Slack client with this adapter. Legacy identity.* sign-in and live app testing remain outstanding.

References: https://slack.com/.well-known/openid-configuration and https://docs.slack.dev/authentication/sign-in-with-slack/.
