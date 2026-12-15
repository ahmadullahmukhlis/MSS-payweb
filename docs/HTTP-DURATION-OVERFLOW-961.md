# Normalize HTTP timeout and retry delay validation for oversized integers

Validate duration range before float conversion, preventing OverflowError for huge Python integers while preserving existing retry and timeout limits.
