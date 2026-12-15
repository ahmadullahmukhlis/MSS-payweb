# Expose outbound Slack and Telegram transports in Converse companion

Use the companion exports SlackSender and TelegramSender with the corresponding reply handlers and explicit destination authorization. Delivery remains at-least-once under queue retries; configure secrets and reconciliation externally.
