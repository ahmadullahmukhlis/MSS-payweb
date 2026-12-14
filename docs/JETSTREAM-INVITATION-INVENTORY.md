# Add owner-only pending team invitation inventory

Use pending_invites with the authenticated team owner. Only unexpired invitations for that team are selected and token digests never leave the database. Pagination uses normalized email and assumes existing Teams.invite writers maintain one invitation per team/email. Emails are personal information; do not log or expose them to other members.
