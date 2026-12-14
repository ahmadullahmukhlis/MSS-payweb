# Expose authorized machine client inventory and token revocation routes

Mount this operator-only router with an authenticated dependency and explicit MachineClientAdmin policy. Use CSRF protection for cookie-authenticated mutations. Revocation deletes current grants for one client; it does not disable future token issuance. Inventory is metadata-only.
