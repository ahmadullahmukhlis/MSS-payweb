# Add ordered batch dependency resolution

resolve_many preflights registration for a bounded list of distinct keys and returns an ordered mapping using the existing resolution and lifetime rules. Factory side effects are not rolled back if a later factory fails.
