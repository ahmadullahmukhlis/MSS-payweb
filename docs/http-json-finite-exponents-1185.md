# Reject overflowing JSON number exponents in HTTP responses

Reject valid-looking JSON floating-point literals that overflow into positive or negative infinity, in addition to existing nonfinite constant and duplicate field checks.
