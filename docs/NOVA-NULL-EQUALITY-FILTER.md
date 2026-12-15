# Support explicit nullable Nova resource filters

A field explicitly declared as type(None) in the trusted filter catalog supports SQL IS NULL matching. Other declared types still reject null values.
