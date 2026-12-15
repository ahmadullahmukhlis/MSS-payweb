# Reject non-ASCII case-folded characters in ULID validation

Constrain case-insensitive ULID recognition to the ASCII Crockford alphabet, preventing Unicode case-fold lookalikes.
