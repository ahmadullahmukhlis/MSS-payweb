# Browser passkey client

New applications include public/pyweb-passkeys.js, served by the generated web route at /pyweb/passkeys.js. Enable the existing opt-in passkey API with PYWEB_PASSKEY_RP_ID and PYWEB_PASSKEY_ORIGIN, install the passkeys extra, and migrate. Production must use HTTPS and the exact configured origin. Localhost is supported for development.

```js
import { enrollPasskey, signInWithPasskey, sessionUser, signOutSession } from '/pyweb/passkeys.js';

// From user-initiated actions, using an existing authorized bearer token:
await enrollPasskey({token, password});
const {csrf_token} = await signInWithPasskey(email);
const user = await sessionUser();
await signOutSession(csrf_token);
```

listPasskeys(token) and removePasskey({id,token,password,otp}) are also provided. Keep tokens in memory and do not log passwords or credential payloads. The helper requires native JSON conversion methods on modern WebAuthn browsers. It does not override password+TOTP policy: users with enrolled MFA still cannot use passkey-only login in this preview.

Existing applications can run pyweb passkeys:install (no overwrite) and explicitly expose the generated file using FileResponse or import it into a frontend bundle. For separately served frontend kits, import the file into the application's frontend source and use an authorized same-origin API proxy; do not forward credentials to arbitrary origins. No per-kit UI or recovery policy is provided here. Browser CI exercises enrollment, listing, cryptographic sign-in, session logout and credential deletion with a virtual authenticator, not physical hardware.
