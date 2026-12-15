# Bound maintenance marker reads and fail closed on oversized files

Read at most 4097 bytes when checking maintenance state; oversized or malformed markers preserve fail-closed behavior.
