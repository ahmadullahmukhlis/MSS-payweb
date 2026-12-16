# Prevent scheduler iteration failures during callback registration changes

Snapshot registered jobs for each tick and skip removed or replaced entries. Callback registration changes take effect on subsequent ticks.
