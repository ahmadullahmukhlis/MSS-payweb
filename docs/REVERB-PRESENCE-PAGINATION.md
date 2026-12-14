# Add authorized keyset pagination for live presence members

Call member_page(presence, principal, channel, authenticated_subject, after=cursor, limit=100) for bounded live, distinct member pages. Authorize every page. Cursor is a subject string; database collation governs ordering. Concurrent joins and leaves can change results. Never treat the inventory as an authorization grant.
