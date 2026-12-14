# Active teams

Install ActiveTeam using the existing explicit schema installation workflow after users and teams. Mount active_team_router(auth) alongside team_router. GET, PUT and DELETE /account/active-team expose owner-scoped selection; ActiveTeams.require(auth.current_user, 'owner', 'admin') checks current membership on each request. Selection is account-wide, not per browser tab. Recheck authorization inside sensitive write transactions; this dependency is not a substitute for transactional tenant enforcement. A complete teams UI remains separate.
