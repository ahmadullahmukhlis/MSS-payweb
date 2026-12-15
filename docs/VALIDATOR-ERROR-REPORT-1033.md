# Add stateless validation error inspection

Validator.errors_for returns an independent mapping of validation messages, or an empty mapping on success. Unexpected custom rule failures still propagate.
