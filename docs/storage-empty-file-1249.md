# Support atomic empty-file creation without overwriting by default

Create an empty local file through the existing atomic writer. Existing files are protected by default; callers can explicitly opt into replacement.
