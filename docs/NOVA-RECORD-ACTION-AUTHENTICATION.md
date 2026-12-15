# Require authentication before Nova record details and actions

Detail reads, record actions and shared record lookup reject missing principals before opening transactions or calling policies. This also protects callers of the shared lookup, including bulk operations. Explicit authorization remains required.
