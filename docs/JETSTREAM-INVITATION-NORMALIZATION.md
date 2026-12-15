# Normalize and validate invitation addresses before writing team invites

Validate normalized email addresses before acquiring team locks or generating invitation tokens. Trim surrounding whitespace and casefold as before; reject malformed, oversized and control-character-containing addresses. This does not verify that a mailbox exists.
