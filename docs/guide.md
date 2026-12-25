# User guide · 使用指南

## First use · 初次使用

Copy the standalone `zotero-scholar` folder to your agent's skills directory. In Codex, use `$CODEX_HOME/skills` or `~/.codex/skills`. Keep SKILL.md one level inside the named folder. Provide Python 3.10+ and either Poppler's pdftotext or pypdf for PDF extraction. No model credentials are needed by the CLI.

将独立包中的 `zotero-scholar` 文件夹复制到客户端技能目录。Codex 使用 `$CODEX_HOME/skills` 或 `~/.codex/skills`。SKILL.md 放在该文件夹第一层。需 Python 3.10+，提取 PDF 时选用 pdftotext 或 pypdf。命令行工具无需模型密钥。

| Request / 请求 | Example / 示例 |
|---|---|
| Preview / 预览 | Use $zotero-scholar to preview these PDFs. No writes. / 用 $zotero-scholar 预览这些 PDF，暂不写入。 |
| Audit / 审查 | Find shared DOIs, root-only items and missing tags. / 找出共用 DOI、仅在根分类和没有标签的文献。 |
| Deep reading / 精读 | Compare methods, evidence and limitations with page references. / 比较方法、证据和局限，附原文页码。 |
| Filing / 归档 | Prepare a reviewed import for this batch. No new folders. / 为这批文献准备可审阅的导入方案，不建新分类。 |

## What changes · 会改变什么

The agent reads the source and prepares a preview. The CLI checks consistency and never edits your Zotero database. The optional desktop script can add records, copies of PDFs, memberships, tags and child notes. Preserve original titles, authors and tags. New profiles use English followed by Chinese in **one note**. Single-language notes are also supported. A translated explanation does not create a second tag.

助手负责阅读并拟定方案。命令行工具检查一致性，不改动 Zotero 原库。可选桌面脚本可以添加条目、PDF 副本、归属、标签和子笔记。保留原题、作者与标签。新配置默认**一条笔记，先英文后中文**。支持单语笔记。标签译名仅作说明，不重复建标签。

**Upgrading from 0.1.1** · Create a fresh snapshot and run `init` to a new filename. Review your research scope and transfer preferences, including any single-language setting. Keep the generated `tree` unchanged. Repeat after reorganizing your target collections.<br>
**从 0.1.1 升级** · 生成新快照，用 `init` 创建另一个配置文件。复核研究范围，再迁移偏好，包括单语选项。保留新生成的 `tree`。调整目标分类结构后也请重新生成配置。

Follow the [step-by-step commands / 分步命令](../skills/zotero-scholar/references/workflow.md) and [filing rules / 分类准则](../skills/zotero-scholar/references/decisions.md). Work from the skill directory for those commands. Each output path must be new.<br>
执行分步命令时进入技能目录，每个输出文件使用新路径。

## Backup and recovery · 备份与恢复

Close the app and make a private copy of the entire data directory. Back up linked files separately. The tool does not do this for you. See [Zotero backup guidance](https://www.zotero.org/support/zotero_data#backing_up_your_zotero_data). Use a disposable test library first. For authorized writes, review the script and prompt in [Run JavaScript](https://www.zotero.org/support/dev/client_coding/javascript_api#running_ad_hoc_javascript_in_zotero). Keep a private copy of the result. Confirm with a fresh snapshot.

退出客户端，私下备份完整数据目录，另行备份链接文件。工具不会代做。先用独立测试库验证。获准写入时，在“运行 JavaScript”中核对脚本与确认提示。结果私下保存，再用新快照复核。

A partial error may leave some changes saved. Stop, inspect the reported record and compare with the backup. Do not replay the script or overwrite a synced library with an older copy.<br>
中途错误可能留下部分更改。先停止，检查报告所列文献并与备份对照。不要重跑脚本，或用旧副本覆盖已经同步的文献库。
