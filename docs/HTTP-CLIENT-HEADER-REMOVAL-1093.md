# Implement immutable fluent header removal

ServiceHttp.without_headers removes explicitly named fluent headers case-insensitively in a clone. Headers configured directly on an injected HTTPX client are not altered.
