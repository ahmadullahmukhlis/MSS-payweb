# Expose authorized Pennant assignment inventory and atomic updates

Mount admin_router with a trusted authenticated dependency. The policy receives actor, operation, feature, subject and value; inventory permission must authorize the full selected feature's subject inventory. Changes are atomic, null resets an override. Apply CSRF protection for cookie-based authentication.
