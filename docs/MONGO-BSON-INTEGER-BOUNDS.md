# Reject scalar integers outside BSON signed 64-bit range

Scalar document values and query operands now reject integers that BSON cannot encode. Existing valid signed-64-bit values and booleans are unchanged.
