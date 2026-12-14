# Paddle payment projection

Install PaddlePayment and InboxEvent via reviewed migrations. Route signed raw transaction events to Payments.handle. It validates signatures, deduplicates in the same transaction and ignores older state. Use a separate account database or namespace per provider environment. Do not grant fulfillment solely from a local projection; compare trusted order amounts and provider state. Webhook endpoint wiring and sandbox replay verification remain required.
