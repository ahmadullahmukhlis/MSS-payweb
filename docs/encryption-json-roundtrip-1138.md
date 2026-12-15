# Add strict JSON encryption and decryption helpers

Encryption.encrypt_json and decrypt_json serialize JSON-compatible data using the existing authenticated MultiFernet key ring. Nonfinite numeric values are rejected when encrypting.
