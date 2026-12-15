# Reject malformed Unicode when generating signed payloads

Encode signed JSON as strict UTF-8, rejecting unpaired Unicode surrogates at issuance. Existing previously generated signatures remain verifiable.
