# Expose authenticated team member and pending invitation pages

Mount roster_router with an authenticated dependency returning the trusted user ID dictionary used by Jetstream. Members can view the bounded team roster; pending invitation email addresses are restricted to owners. No token digests are returned.
