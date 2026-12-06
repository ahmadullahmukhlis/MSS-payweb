# OAuth consent replay protection

A signed consent form is consumed transactionally on either approval or denial. A replay of a denied form is rejected, including attempts to change the decision to approval. Only approval creates an authorization code. Denial returns access_denied and the original client state. Duplicate form fields and bodies larger than 16 KiB are rejected. The parser checks incoming chunk size before appending it to the buffer; configure reverse-proxy body limits as well.

This is hardening of the experimental public-client authorization-code flow, not a complete OAuth or OpenID Connect implementation. Confidential clients, refresh grants, additional scope handling, discovery and conformance testing remain separate tasks.
