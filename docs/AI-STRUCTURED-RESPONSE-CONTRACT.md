# Validate structured AI provider response envelopes before parsing output

Malformed provider envelopes and excessively nested JSON now fail with ValueError instead of incidental attribute or recursion errors. Existing strict schema, refusal and completion checks remain in effect. Never treat provider output as authority to execute side effects.
