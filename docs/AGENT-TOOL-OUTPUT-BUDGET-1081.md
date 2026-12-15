# Add separate bounded agent answer output configuration

Agent accepts an explicit UTF-8 answer byte budget separate from tool-result and conversation budgets. Oversized answers are rejected rather than silently truncated.
