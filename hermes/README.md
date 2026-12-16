# 3GPP Scout for Hermes Agent

3GPP Scout searches an index of public 3GPP specifications (TS and TR, Rel-15 through Rel-21), meeting contributions (TDocs), meeting decisions and company positions. Every excerpt carries its document number, version, clause and a link to the official 3GPP source.

This is a portable Agent Plugin: configuration and one skill, no local code.

## Install

```bash
hermes plugins install 3gpp-scout --enable
hermes mcp login 3gpp-scout
```

Hermes opens a browser to sign in. Create a free Scout account with your email (no card), approve access, then start a new session so the tools load.

Without the catalog, add the server directly:

```bash
hermes mcp add 3gpp-scout --url https://api.3gppscout.com/mcp/ --auth oauth
```

## Example prompts

- What does TS 24.501 say the UE does when registration is rejected with 5GMM cause #7? Quote the clause.
- What did RAN1 #126 agree on NTN? Give the TDoc numbers.
- Read TS 38.331 Rel-18 clause 5.3.5.3 and tell me what changed in Rel-19.

## What Hermes connects to

- One hosted server: `https://api.3gppscout.com/mcp/` (Streamable HTTP, OAuth 2.1 with PKCE and dynamic client registration). Hermes stores and refreshes the token.
- Your questions and tool arguments go to api.3gppscout.com. Nothing runs locally: no Python, shell commands, background processes, files written or telemetry.
- Most tools only read. Four tools change your own Scout account's follows (`follow_topic`, `update_followed_topic`, `unfollow_topic`, `follow_patent`). The server is declared `trust: untrusted`, so Hermes asks before those calls.
- Calls count against your Scout account's monthly request limit. Nothing is sold inside the plugin.

## 中文说明

3GPP Scout 检索 3GPP 规范（TS、TR，Rel-15 至 Rel-21）、会议文稿（TDoc）、会议结论和公司立场，每条摘录都附规范编号、版本、条款和 3GPP 官方链接。

安装：`hermes plugins install 3gpp-scout --enable`，然后 `hermes mcp login 3gpp-scout`，用邮箱注册免费 Scout 账号并授权，重开会话即可使用。

示例提问：

- 「TS 24.501 中注册被拒、5GMM cause #7 时 UE 应该怎么做？请引用条款。」
- 「RAN1 #126 关于 NTN 达成了哪些结论？给出 TDoc 编号。」

中文设置指南：[3gppscout.com/zh/hermes/](https://3gppscout.com/zh/hermes/)

## Links

- Setup: [3gppscout.com/mcp/](https://3gppscout.com/mcp/?src=hermes-catalog)
- Privacy: [3gppscout.com/privacy/](https://3gppscout.com/privacy/)
- Support: [contact@3gppscout.com](mailto:contact@3gppscout.com)

## Trade mark notice

3GPP Scout is an independent product and is not affiliated with, endorsed or sponsored by 3GPP, ETSI or any 3GPP Organizational Partner. 3GPP™ is a trade mark of ETSI registered for the benefit of its Members and of the 3GPP Organizational Partners. Excerpts are quoted for reference and the official documents govern. Copyright, correction or removal requests: contact@3gppscout.com.
