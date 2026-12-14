# Add policy-scoped team membership pagination

Call member_page(teams, authenticated_uid, team_id) for a bounded member roster. Current membership is checked on each page; the owner is returned separately and never duplicated. Use the existing team permission service for mutation authorization. Concurrent membership changes may affect later pages.
