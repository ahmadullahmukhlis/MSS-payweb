# Add bounded updated-before filtering to owner-scoped agent inventory

run_page accepts updated_before as an exclusive epoch cutoff. It composes with the inclusive updated_since boundary, owner scope, state and cursor, rejecting reversed or empty time windows.
