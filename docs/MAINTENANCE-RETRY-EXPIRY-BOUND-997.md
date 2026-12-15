# Cap maintenance Retry-After at the remaining scheduled downtime

For expiring maintenance windows, Retry-After is capped at the ceiling of the remaining duration so clients are not instructed to wait longer than the scheduled downtime.
