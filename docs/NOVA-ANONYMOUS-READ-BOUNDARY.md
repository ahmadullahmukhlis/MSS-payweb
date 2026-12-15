# Reject missing principals in Nova resource inventory and list operations

Administrative inventory and page reads require a non-null authenticated principal, even if a resource policy is permissive. Authentication dependency and row scope still remain application-owned.
