# MSS PyWeb encryption

Authenticated encryption and purpose-bound encrypted records. Illuminate-inspired companion.

EncryptedRecords wraps the existing Fernet key ring with explicit purpose checking and size limits. Keep keys outside source code; configure rotation and retention yourself. This is not Laravel ciphertext compatibility.

Build with `python -m build packages/encryption` and install with matching core wheel. Not published to PyPI. Full Laravel parity is not claimed.
