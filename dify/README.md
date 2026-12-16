# 3GPP Scout for Dify

Search 3GPP specifications (TS and TR, Rel-15 through Rel-21), meeting contributions (TDocs), meeting decisions and company positions from Dify agents and workflows. Every excerpt carries its document number, version, clause and a link to the official 3GPP source.

Source: https://github.com/carrotlabsai/3gpp-scout-mcp/tree/main/dify

## Setup

1. Create a free 3GPP Scout account at https://app.3gppscout.com (email sign-in, no card).
2. Create an API key at https://dashboard.3gppscout.com/dashboard/api-keys.
3. In Dify, install the plugin, open Tools, 3GPP Scout, Authorize, and paste the key.
4. Add the tools to an Agent app or a workflow.

The plugin connects to `https://api.3gppscout.com/mcp/` over HTTPS and needs outbound internet access from the plugin runtime.

## Tools

| Tool | What it does |
|---|---|
| `search_specs` | Find the clauses that define a behavior, procedure, message or parameter |
| `read_clause` | Read one clause with its version, release and official link |
| `lookup_reference` | Look up a NAS cause code, timer, IE, message or defined term |
| `get_procedure` | Get a whole signaling procedure in order |
| `search_meeting_documents` | Search TDocs by topic, group, meeting, spec or company |
| `get_meeting_decisions` | List what a meeting agreed, approved or rejected |
| `get_tdoc` | Get one TDoc by number |
| `company_positions` | Find which companies proposed, supported or opposed something |

All tools only read. Each call counts against your Scout account's monthly request limit; the free plan includes 300 requests a month.

## Example prompts

- What does TS 24.501 say the UE does when registration is rejected with 5GMM cause #7? Quote the clause.
- What did RAN1 #126 agree on NTN? Give the TDoc numbers.
- Read TS 38.331 Rel-18 clause 5.3.5.3 and tell me what changed in Rel-19.

Dify can also connect to Scout as an MCP server (Tools, MCP, add `https://api.3gppscout.com/mcp/`) with OAuth sign-in instead of an API key.

## Support

contact@3gppscout.com. Privacy: [PRIVACY.md](PRIVACY.md) and https://3gppscout.com/privacy/.

3GPP Scout is an independent product and is not affiliated with, endorsed or sponsored by 3GPP, ETSI or any 3GPP Organizational Partner. 3GPP™ is a trade mark of ETSI registered for the benefit of its Members and of the 3GPP Organizational Partners. Excerpts are quoted for reference and the official documents govern.
