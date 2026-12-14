# Add bounded expired standalone personal-token maintenance

Run as internal scheduled maintenance only. The service prunes expired standalone personal credentials in bounded batches and rechecks expiry when deleting. It does not revoke live credentials or change user accounts.
