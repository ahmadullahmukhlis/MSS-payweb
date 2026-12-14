# Add bounded cleanup for invalidated active team selections

Use prune_selections from scheduled maintenance to clear invalidated active selections. Membership is rechecked in the delete predicate. This does not replace request-time authorization; concurrently changing memberships may require subsequent maintenance passes.
