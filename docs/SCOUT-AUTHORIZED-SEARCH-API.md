# Add authenticated scoped Scout search HTTP endpoint

Mount search_router with a trusted authenticated identity dependency, an endpoint authorization policy, a SQL ownership scope and explicit output projection. Search hit IDs are hydrated against current SQL permissions; unapproved hits disappear. A sparse page does not imply the provider has no more hits. Never let clients select arbitrary indexes or projections.
