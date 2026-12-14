# MSS PyWeb Socialite

Browser-bound OAuth login and provider adapters.

Build with `python -m build packages/socialite` and install the resulting wheel alongside the matching core wheel. Import `SocialConfig`, `SocialLogin`, `SocialAttempt`, `SocialIdentity`, `DiscordSocialLogin` from `mss_pyweb_socialite`.

Use a trusted SocialConfig and explicit Auth integration, with exact registered callback URLs and HTTPS. The existing implementation supports Google, GitHub and optional Discord; it uses browser-bound state and PKCE. Apply identity migrations and verify each provider's live configuration. This is not a complete Laravel Socialite driver catalog.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
