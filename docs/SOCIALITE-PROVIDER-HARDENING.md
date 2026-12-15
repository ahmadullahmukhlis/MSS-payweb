# Socialite provider response hardening

Google and GitHub requests explicitly disable redirects even when a caller-owned HTTP client enables them. GitHub login requires exactly one verified primary email on a complete bounded email page; oversized or paginated results fail closed. The Google JWKS selection rejects duplicate matching keys and malformed key inventories. The client secret is omitted from SocialConfig repr, not from serialization; never log or expose configuration objects. Live provider and regression tests remain required.
