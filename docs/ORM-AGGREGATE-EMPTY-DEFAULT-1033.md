# Add explicit null aggregate fallback without altering zero values

aggregate_or uses the existing scoped aggregation implementation and substitutes a caller-defined default only for SQL NULL. Numeric zero and count results are preserved.
