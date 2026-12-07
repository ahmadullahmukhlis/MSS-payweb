# Team management

Import pyweb.teams models before generating migrations. Mount team_router(auth, deliver) from pyweb.team_routes. The existing bearer dependency authenticates each request; deliver(email,token) is a trusted mail adapter. Tokens are hashed at rest and single use. Owner alone may mutate membership and transfer ownership. Admin role is an application permission label, not an implicit owner privilege. Invite delivery, verified-email enforcement, pagination, rate limits and production concurrency testing require application review. Run python -m pytest -q tests/test_teams.py.
