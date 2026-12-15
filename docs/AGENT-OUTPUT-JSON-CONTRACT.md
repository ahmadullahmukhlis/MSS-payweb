# Normalize invalid persistent agent output serialization failures

Non-JSON values, non-finite numbers and cyclic structures fail with a consistent validation error before a run changes state.
