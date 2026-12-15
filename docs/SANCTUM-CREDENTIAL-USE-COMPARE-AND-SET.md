# Reject malformed personal-token grants and concurrent credential replacement

Token authentication rejects malformed stored grant lists and rechecks digest, expiry and ability JSON at the last-used update. A concurrent rotation or policy change detected by that conditional update denies the request. This is not retroactive cancellation of already authenticated requests.
