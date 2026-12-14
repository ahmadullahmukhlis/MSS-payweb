# Add server-policy-gated Redis event publishing

Construct ChannelPublisher(RedisBroadcast(...), policy). Call publish with an authenticated principal, a trusted channel and event name. Policy must authorize publication, independently of subscription rights. Payloads are bounded JSON. Redis delivery is ephemeral and subscriber counts are not delivery confirmations.
