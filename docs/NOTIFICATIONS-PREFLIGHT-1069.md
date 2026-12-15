# Validate notification channels before delivering messages

Notification channel selection is validated completely before sending, preventing deliveries caused by malformed, duplicate, or unregistered selections. Delivery failures themselves are not transactional.
