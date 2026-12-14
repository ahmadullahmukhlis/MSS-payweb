# Apply safe provider failure handling to Scout management endpoints

Scout management endpoints now share the existing safe search provider error boundary. Connection failures and malformed responses return 502, timeouts return 504, and access denials return 403. No provider exception details are returned.
