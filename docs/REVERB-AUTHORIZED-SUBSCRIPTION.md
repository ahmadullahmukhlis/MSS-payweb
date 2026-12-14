# Add policy-checked Redis subscriptions with authorization revalidation

Use subscribe_channel with the trusted principal and exact channel authorization callback. Permission is rechecked immediately before and after each receive; callers must close the context on revocation. The transport is ephemeral and does not replay missed messages. Live Redis and multi-process revocation tests remain required.
