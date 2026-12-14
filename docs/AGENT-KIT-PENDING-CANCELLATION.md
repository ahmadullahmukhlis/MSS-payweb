# Add atomic cancellation of owner-scoped pending agent runs

Cancellation competes atomically with the existing pending-to-running claim. It records a failed terminal run with a clear cancellation message to preserve the current state contract. Running work cannot be interrupted or rolled back; use explicit cooperative cancellation for that future feature. Derive owner from trusted authentication.
