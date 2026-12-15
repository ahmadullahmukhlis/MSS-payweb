# Expose scope-aware dependency resolution status

Container.resolved reports whether a reusable instance is currently cached, including only the current active scope and current binding. Transient resolutions are not tracked.
