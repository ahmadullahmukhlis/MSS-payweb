# Reject exponent-overflow values in strict AI structured responses

Strict structured completion rejects overflowing exponent notation in addition to JSON NaN/Infinity literals. This validation applies before Pydantic conversion, even when the caller's schema permits non-finite float values.
