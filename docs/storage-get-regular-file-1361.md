# Route complete file reads through regular-file checks

Apply the existing regular-file read guard to complete file reads. This preserves the unbounded get API; use get_bounded for untrusted sizes.
