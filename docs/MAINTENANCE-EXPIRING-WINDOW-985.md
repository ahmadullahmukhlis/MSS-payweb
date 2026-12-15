# Support optional automatically expiring maintenance windows

Maintenance.down accepts an optional duration of 1 to 604800 seconds. Once expired the marker is treated as inactive without deleting it, avoiding a race with a concurrent new maintenance window. Omitting duration retains indefinite maintenance.
