# MSS PyWeb reverb

Configure a trusted Redis connection (install core redis extra), apply the shared presence migration, and supply authenticated channel membership policy to Presence and presence_router. Redis Pub/Sub is ephemeral and cannot replay missed messages; this companion does not claim Pusher protocol compatibility.

Build with `python -m build packages/reverb` and install alongside the matching core wheel. Not yet published to PyPI. Existing companion-wheel CI discovers this package automatically.

## Integrated runtime APIs

Import `member_page`, `ChannelPublisher` directly from this companion. Existing authentication, data scope and policy requirements apply; consult the corresponding core service docs.
