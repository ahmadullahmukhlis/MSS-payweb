# Browser session management

Mount session_router with Auth, a dedicated signing key and explicit authorization. Browser authentication and existing CSRF validation apply to mutations. Listing returns short-lived signed session handles and expiry, not raw session cookies. The handles contain encoded session digests, not encryption; treat them as private and never log them. The current session must use logout. Use recent-password confirmation in the authorization policy when required. This does not collect device fingerprints or IP history.
