# Add Bitbucket OAuth login with confirmed primary email

Configure BitbucketLogin and a confidential Bitbucket Cloud OAuth consumer with account and email scopes. Fixed provider endpoints and Basic client authentication are used. The adapter fails closed if the email inventory is incomplete; it does not follow arbitrary pagination URLs. The inherited PKCE parameters require live compatibility verification with the provider. Reference: https://developer.atlassian.com/cloud/bitbucket/oauth-2-connect/ and https://developer.atlassian.com/cloud/bitbucket/rest/api-group-users/.
