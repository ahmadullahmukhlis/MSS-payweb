# Add Valet-inspired local HTTPS domain and proxy configuration

Define Site('app.test', 8000), write a Caddyfile in a dedicated directory and inspect the hosts entries before adding them manually to your development machine. Run caddy validate --config Caddyfile and caddy run --config Caddyfile. The proxy listens only on 127.0.0.1 and uses high ports; HTTPS uses Caddy's local CA with automatic trust installation disabled. Trust a reviewed local CA only if required. No privileged host-file edits, certificate trust changes, automatic DNS or live proxy execution are performed by this module.
