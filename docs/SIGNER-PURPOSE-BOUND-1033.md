# Implement purpose-bound signed application values

Signer.sign_for and verify_for bind signed values to an explicit purpose using the existing signed expiry envelope. All consumers that require purpose separation must use verify_for; legacy generic verify remains unchanged.
