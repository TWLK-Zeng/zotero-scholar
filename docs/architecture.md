# Architecture · 架构

| Component / 组件 | Responsibility / 职责 |
|---|---|
| SKILL.md | Scope, research judgment and handoff / 确定范围、研究判断与交接 |
| references | Profile, classification and note rules / 研究配置、分类与笔记规则 |
| library.py | PDF extraction, temporary snapshot and audit / 提取、临时快照和审查 |
| planner.py | Identity checks, aliases and topic gates / 身份核对、别名与新分类门槛 |
| scholar.py | CLI, review token, export and verification / 命令行、预览凭据、导出与核验 |
| native.js | Experimental personal-library additions / 个人库实验性追加操作 |

The agent supplies semantic judgments. Structured checks constrain what can be proposed. The review token covers the snapshot, profile, batch and decisions. Recompute after changes. Tokens are not signatures. The handoff embeds escaped JSON data in a fixed template, checks live state twice and asks for confirmation. Native saves are independent.

语义判断由助手完成，程序约束可执行范围。预览凭据覆盖快照、配置、批次和决策。变更后重算，凭据不具签名效力。脚本把转义后的 JSON 嵌入固定模板，两次核对当前状态并请求确认。每次原生保存独立执行。

No remote writer, plugin, direct database edits, automatic merges or background watcher. The schema uses stable English field names across languages.<br>
不提供远程写入、插件、直接改库、自动合并或后台监控。不同语言使用统一英文字段名。
