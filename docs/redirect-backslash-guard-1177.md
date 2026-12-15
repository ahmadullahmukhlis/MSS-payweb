# Fix backslash bypass in local redirect validation

Reject literal and percent-decoded backslashes in local redirect destinations before route registration, preventing browser URL normalization from changing destination.
