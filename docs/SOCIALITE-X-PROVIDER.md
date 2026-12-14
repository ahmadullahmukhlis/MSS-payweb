# Implement X OAuth 2.0 PKCE login with confirmed email

Configure a confidential X OAuth 2.0 web application and an exact redirect URI. This adapter requests users.email and reads confirmed_email, not the public verified badge. The inherited browser-bound state and PKCE flow remain mandatory. Missing confirmed email fails closed. Live app access and billing/permission requirements must be verified. References: https://docs.x.com/fundamentals/authentication/oauth-2-0/authorization-code and https://docs.x.com/x-api/users/get-my-user.
