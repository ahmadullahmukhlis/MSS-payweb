# Harden durable broadcast channel and cursor validation

BroadcastBus validates channel identity and signed 64-bit cursors before database access. The polling router requires an explicit True authorization decision.
