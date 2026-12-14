# Redis browser channels

Echo.channel(name, listener, {transport: 'redis', onGap: refresh}) connects to the existing authenticated Redis WebSocket adapter. UUID-like event IDs are deduplicated in a bounded recent-ID set. The onGap callback notifies the application that messages may have been lost when reconnecting; refresh authoritative state rather than expecting replay. The default durable transport and numeric cursor remain unchanged. Redis mode is read-only and does not implement Pusher/Echo protocol compatibility or presence.
