# Reactive component disposal

Mount release_router with the same current_user dependency as LiveComponents.router. POST /live-components/{name}/{identity}/unmount with the current version and normal session/CSRF or bearer credentials. The existing component policy must allow the unmount action; disposal is scoped to owner, name, expiry and version. A stale tab cannot delete newer state. Existing TTL pruning remains the fallback for disconnected clients. Upload cleanup follows the existing upload retention lifecycle; this change does not implement browser DOM morphing.
