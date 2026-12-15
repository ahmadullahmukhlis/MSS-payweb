# Implement bounded strict S3 JSON reads

Read S3 JSON through the existing bounded UTF-8 reader, rejecting duplicate fields, nonfinite constants and overflowing exponents.
