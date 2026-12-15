# Validate queue handler registration and worker settings

Queue construction now requires positive integer attempt and lease settings. Registered job names must be nonblank, at most 200 characters, and contain no ASCII control characters. Handlers must be callable and with_context must be boolean. Intentional re-registration remains supported.
