---
name: coze-knowledge
description: >
  Use when the user asks questions that may be answered by an internal
  Coze knowledge base — internal docs, project notes, reference material,
  or anything uploaded to Coze dataset 7613665239662690356.
  Examples: "查一下知识库里关于 P.O.P. 的资料", "我们在 Coze 里有没有 X 的说明",
  "总结知识库里关于 Y 的内容".
user-invocable: true
metadata:
  openclaw:
    emoji: "📚"
    skillKey: "coze-knowledge"
---

# Coze 知识库检索

通过运行 `scripts/coze_search.py` 脚本查询内部 Coze 知识库(数据集 `7613665239662690356`,无 LLM,纯向量检索)。

## 使用方法

当用户问题匹配本 skill 的描述(查询知识库),运行:

```bash
python3 /Users/yangxq/Code/coze-knowledge-bridge/scripts/coze_search.py "<用户的原始问题>" --top-k 5
```

或者要求 JSON 输出供下游解析:

```bash
python3 /Users/yangxq/Code/coze-knowledge-bridge/scripts/coze_search.py "<问题>" --json
```

脚本会:
1. 用 OAuth JWT(`.env` 里的 `COZE_OAUTH_*`)拿 access_token
2. POST Coze workflow `/v1/workflow/run`(workflow_id 在 `COZE_WORKFLOW_ID`)
3. 解析返回的 chunks(`output` + `documentId`)
4. 把 `<br>` 转成换行,格式化打印(或输出 `--json`)

## 拿到 chunks 后

- 用中文**总结**用户问题
- **引用来源**:标注每个关键事实来自哪个 documentId(可以用 doc id 后 4 位作为短引用)
- 不要把 chunks 原文整段念给用户
- 如果 chunks 跟用户问题不相关,直接说"知识库里没找到匹配的内容",不要硬扯

## 配置位置(不要在脚本里硬编码)

- OAuth 三件套 + workflow_id:`~/Code/coze-knowledge-bridge/.env`(chmod 600)
- 鉴权逻辑:`~/Code/coze-knowledge-bridge/coze_auth.py`

## 不支持

本 skill 仅在支持 AgentSkills 的 AI 工具中可用(Claude Code、OpenClaw)。**codex CLI 和 Cursor 不支持 skill 机制**,跑不了本 skill — 那两个工具要走 MCP 路径(见 README 历史版本)。