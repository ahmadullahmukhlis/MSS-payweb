# Support bounded atomic local filesystem copying

Storage.copy accepts a byte budget enforced by the existing atomic stream writer; an oversized copy leaves the destination untouched.
