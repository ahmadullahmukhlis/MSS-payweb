# Bound queue retry configuration to portable integer range

Retry and lease configuration values must fit signed 32-bit integer bounds; oversized values fail during worker setup.
