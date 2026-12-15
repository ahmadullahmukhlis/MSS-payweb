# Support immutable removal of service client authorization

without_auth clears fluent bearer and Basic authentication options from a clone. A caller-supplied HTTPX client's default headers or authentication configuration remain the responsibility of its owner.
