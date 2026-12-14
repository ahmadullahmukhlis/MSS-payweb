# Add Envoy-inspired explicit SSH deployment task runner

Deployment runs a preconfigured sequence of trusted remote command argument tuples through OpenSSH, with strict host-key checks, no agent forwarding and noninteractive authentication. Use dry_run=True to inspect commands. Configure known_hosts and least-privilege SSH credentials separately. No user-supplied command execution, automatic host trust, automatic rollback or secret management is provided. Stops at the first failure. This is an initial Envoy-style runner, not a complete deployment orchestration service.
