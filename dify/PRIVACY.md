# Privacy

This plugin sends each tool call's arguments (your search terms, spec and clause numbers, meeting and TDoc numbers, company names) and your 3GPP Scout API key to `https://api.3gppscout.com/mcp/` over HTTPS. It sends nothing else and calls no other host.

The plugin itself stores, logs and forwards no user data. Dify keeps your API key as an encrypted provider credential.

3GPP Scout processes requests under its privacy policy: https://3gppscout.com/privacy/. It keeps a record of each request on your Scout account, with a limited summary of the query, to count usage, fix failures and check result quality. Questions: contact@3gppscout.com.
