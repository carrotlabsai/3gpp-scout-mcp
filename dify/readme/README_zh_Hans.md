# 3GPP Scout 协议检索

在 Dify 的 Agent 和工作流中检索 3GPP 规范（TS、TR，Rel-15 至 Rel-21）、会议文稿（TDoc）、会议结论和公司立场。每条摘录都附规范编号、版本、条款和 3GPP 官方链接。

## 设置

1. 在 https://app.3gppscout.com 用邮箱注册免费账号，无需银行卡。
2. 在 https://dashboard.3gppscout.com/dashboard/api-keys 创建 API key。
3. 在 Dify 安装插件，打开 工具、3GPP Scout、授权，粘贴 API key。
4. 把工具加入 Agent 应用或工作流。

## 示例提问

- 「TS 24.501 中注册被拒、5GMM cause #7 时 UE 应该怎么做？请引用条款。」
- 「RAN1 #126 关于 NTN 达成了哪些结论？给出 TDoc 编号。」
- 「读一下 TS 38.331 Rel-18 第 5.3.5.3 节，并说明 Rel-19 有什么变化。」

所有工具均为只读。每次调用计入 Scout 账号的月度请求额度，免费版每月 300 次。

中文设置指南：https://3gppscout.com/zh/dify/ 。联系：contact@3gppscout.com

3GPP Scout 是独立产品，与 3GPP、ETSI 及任何 3GPP 组织伙伴无关联，也未获其认可或赞助。
