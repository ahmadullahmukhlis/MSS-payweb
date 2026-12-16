# Prevent dependency factories from replacing actively resolving bindings

Prevent stale singleton publication when a factory attempts to rebind its own active key.
