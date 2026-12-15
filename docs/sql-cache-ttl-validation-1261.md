# Validate SQL cache write TTL before database mutation

Align SQL cache put TTL validation with add and touch. Reject booleans, fractional durations, nonfinite numbers and durations beyond one year.
