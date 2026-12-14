# Add ownership-checked Stripe refund retrieval

Use refund_detail only with an explicit refund_detail permission. The referenced payment is independently verified against the customer's account, and the refund must reference that exact payment. The response contains only the existing sanitized refund summary fields. No provider mutation is performed.
