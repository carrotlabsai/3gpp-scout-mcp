# Installing 3GPP Scout (for AI agents such as Cline)

3GPP Scout is a hosted MCP server. There is nothing to clone, build or run locally, and no API key goes in the config.

1. Add this entry to the MCP settings file (in Cline: MCP Servers, Configure, `cline_mcp_settings.json`), keeping any existing servers:

   ```json
   {
     "mcpServers": {
       "3gpp-scout": {
         "type": "streamableHttp",
         "url": "https://api.3gppscout.com/mcp/",
         "disabled": false
       }
     }
   }
   ```

2. Save. The server answers `401` until the user signs in. Authenticate the server when the client offers it: a browser opens the 3GPP Scout sign-in page (email sign-in, free plan, no card), and the client stores the OAuth token.

3. Check it works with a question such as "What does 5GMM cause #7 mean in TS 24.501?". Answers cite spec, version and clause with an official 3GPP link.

Notes for the agent:

- Endpoint: `https://api.3gppscout.com/mcp/` (Streamable HTTP, OAuth 2.1 with dynamic client registration).
- Do not ask the user for an API key and do not put one in the MCP config.
- Setup help for other clients: https://3gppscout.com/mcp/
