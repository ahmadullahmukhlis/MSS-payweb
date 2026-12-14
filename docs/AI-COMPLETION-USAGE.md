# Implement typed AI completion results with validated token usage

Use complete_with_usage when the application needs provider-reported token counts. Missing or inconsistent usage and truncated completions fail instead of silently returning zero. Token counts are not monetary cost estimates, and this adapter only supports text responses with a complete usage record.
