# Support atomic no-clobber local file moves

Support overwrite=False using exclusive hard-link publication followed by source removal. Existing overwrite behavior stays the default. Both paths must be on the same filesystem for no-clobber mode.
