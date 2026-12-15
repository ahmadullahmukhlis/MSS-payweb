# Validate distributed scheduler registrations before mutation

Validate integer intervals up to 12 hours, matching the maximum underlying lease duration after doubling; reject invalid callbacks and duplicate names.
