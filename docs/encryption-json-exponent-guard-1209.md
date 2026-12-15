# Reject overflowing JSON number exponents in encrypted payloads

Reject floating-point exponent overflow when decoding authenticated encrypted JSON, in addition to the existing nonfinite constants and duplicate keys.
