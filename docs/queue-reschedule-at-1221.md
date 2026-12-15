# Support absolute-time rescheduling of pending jobs

Reschedule pending standalone jobs using a timezone-aware datetime. Round upward to whole seconds and use the existing rescheduling bounds and claim-state checks.
