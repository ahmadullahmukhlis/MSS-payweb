# Bound OAuth request-path cleanup and reject expired callback races

Authorization starts prune at most 100 expired attempts in the request transaction. Schedule the existing bounded maintenance helper for additional cleanup. The callback checks the exact generated state and browser token shape and expiration at consumption. Valid in-flight flows use the existing 43-character tokens.
