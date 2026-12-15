# Validate queued Telegram reply payloads before invoking agents

The Telegram worker independently validates the exact queue payload, positive chat identity, event identity and bounded UTF-8 input before invoking the resolver. It rejects blank or oversized UTF-8 responses. Outgoing idempotency remains the responsibility of the trusted send adapter.
