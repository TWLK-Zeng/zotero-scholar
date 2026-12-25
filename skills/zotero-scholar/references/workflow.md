# Local workflow · 本地流程

Use Python 3.10+. Run from the skill directory. For each command below replace PRIVATE with a new private folder outside the project and Zotero. Paths and keys are examples. Use trusted local inputs. No cloud API, SQL writer or automatic execution.

使用 Python 3.10+，在技能目录执行。把 PRIVATE 换成项目及 Zotero 外的私有目录，路径与键均为示例。只使用可信本地资料。工具不调用云端 API、不写原库、不自动执行导入。

## 1. Inspect · 检查

```sh
python -B scripts/scholar.py snapshot "BACKUP/zotero.sqlite" "PRIVATE/lib.json"
python -B scripts/scholar.py roots "PRIVATE/lib.json"
python -B scripts/scholar.py audit "PRIVATE/lib.json" ROOTKEY
python -B scripts/scholar.py init "PRIVATE/lib.json" ROOTKEY "PRIVATE/profile.json"
python -B scripts/scholar.py extract "PRIVATE/text" "PAPERS/article.pdf"
```

Use a closed, consistent backup. SQLite opens a temporary copy. The inventory includes personal-library metadata and deleted identities for matching, excluding note bodies. For authorized PDF checks, rerun snapshot with a new output path and use that snapshot for audit, init and plan.

使用退出客户端后制作的一致备份。SQLite 仅打开临时副本。快照包含个人库元数据和回收站条目标识，不收录笔记正文。获准检查附件时，用新文件名重新生成快照，再用新快照执行 audit、init、plan。

```sh
python -B scripts/scholar.py snapshot "BACKUP/zotero.sqlite" "PRIVATE/checked.json" --storage "BACKUP/storage" --storage-root ROOTKEY
```

This limits PDF hashing to active items in the chosen subtree. It cannot detect file-only duplicates elsewhere. Omit the root option only with permission to hash available managed PDFs across the library. An unverified attachment may be linked, missing or outside the hashing scope. Inspect sparse pages and version flags. Confirm each DOI on the source page before using it.

上例只读取目标分类树下有效条目的托管 PDF，无法凭文件指纹排查范围外的重复项。只有获准核对全库附件时才省略 --storage-root。未核验的附件可能是链接文件、文件缺失或超出读取范围。检查文字稀少页及版本提示，使用 DOI 前核实对应原页。

Use one profile per root. Edit topic, scope descriptions, aliases (variant → preferred), vocabulary, policy (conservative or balanced), maxCollections (1–3), density, language and noteLimit (40–12000). Keep keys exact. Refresh moved paths. Single-language notes are supported.

每个根分类一份配置。可编辑主题、分类边界、别名（变体→首选词）、词表、策略、分类上限、标签密度、语言和长度。保留真实键，目录移动后更新。支持单语笔记。

For older profiles without tree, or after changes to the target tree, run init with a fresh snapshot and filename. Review scope and copy your preferences across. Leave tree as generated. Use the original profile to verify an approved new category before refreshing.<br>
旧配置缺少 tree 或目标目录有变化时，请用新快照和新文件名执行 init，再按新目录核对范围并迁移偏好。保留自动生成的 tree。若本次获准新建分类，先用原配置执行 verify，再刷新。

## 2. Plan · 预览

A fictional existing paper / 虚构已有条目：

```json
{"papers":[{
  "existingKey":"ITEM0001",
  "title":"Measuring shade on walking routes",
  "authors":[{"firstName":"Ari","lastName":"Lee"}],
  "year":2025, "kind":"journalArticle", "folders":["FOLD0001"],
  "tags":["Shade","Walking","Thermal Comfort","Field Survey","Urban Design"],
  "short":"Street shade / 街道遮阴",
  "summary":"The survey measured afternoon shade only.\n\n该调查仅测量午后遮阴情况。",
  "evidence":"Methods, PDF p. 2 / 方法，PDF 第 2 页",
  "reason":"Shade is the outcome / 遮阴是研究指标"
}]}
```

For new records omit existingKey and provide absolute pdf and sha256 from extract. Include a verified doi when available. A title, first surname and year match needs an explicitly checked existingKey unless DOI or file evidence confirms identity. Review full authors first. Hold conflicts rather than bypassing checks. Optional fields maps Zotero names to strings. See KINDS and FIELDS in scripts/planner.py. Use {"name":"Organization"} for a collective author. Dates use year precision.

新条目省略 existingKey，填入 extract 返回的绝对路径 pdf 和 sha256，有可靠 doi 时一并填写。只有题名、首位作者姓氏和年份吻合时，须先核对完整作者再指定 existingKey。不得删减冲突字段绕过检查。可选 fields 使用 Zotero 字段与字符串值，支持范围见脚本。机构作者用 {"name":"机构名"}，日期精确到年。

Use [] for root-only. For a reviewed topic use ["@new"] alone on each supporting paper. Add a top-level proposal with name, scope, boundary, whyNotTags, independence (four explanations ≥15 characters each), and excluded (every descendant key → reason ≥10 characters). See decisions.md.

仅归根用 []。申请新分类时，每篇支持文献仅填 ["@new"]。顶层 proposal 包含 name、scope、boundary、whyNotTags、independence（四项说明各至少 15 字符），以及 excluded（每个后代分类键对应至少 10 字符的理由）。详见分类规则。

```sh
python -B scripts/scholar.py plan PRIVATE/lib.json PRIVATE/profile.json PRIVATE/batch.json PRIVATE/review.json
```

Preview up to 100 papers. The additions totals count memberships (including any new root assignments), tag assignments, notes and PDF copies. Separate conflicts and re-evaluate every remaining decision. Stop here for review requests.

每批预览最多 100 篇。additions 汇总新增分类归属（含新加入根分类）、标签关联、笔记与 PDF 副本数。隔离冲突后重审剩余决策。只要求预览时到此结束。

## 3. Optional import · 可选导入

Only after user approval and a recoverable backup, export 1–10 changed papers. New folders additionally require --approve-category "Exact name". The token binds the inputs; it does not prove consent. The tool makes no backup.

明确授权、完成可恢复备份后，每批导出 1–10 篇有变化的文献。新分类另需 --approve-category "批准的全名"。凭据用于比对输入，不能代替授权。工具不自动备份。

```sh
python -B scripts/scholar.py export PRIVATE/lib.json PRIVATE/profile.json PRIVATE/batch.json PRIVATE/apply.js --reviewed TOKEN --backup-confirmed
```

Experimental. The researcher must inspect the generated data and script, try a disposable profile first and run it personally in Zotero → Tools → Developer → Run JavaScript (async). Keep syncing and edits idle. Never run third-party handoffs. Saves are independent. Stop on partial success. Preserve the report and inspect before creating a new plan. Never replay an old script.

实验功能。使用者须核对脚本、路径与数据，先在独立测试环境试用，再自行在 Zotero → 工具 → 开发者 → 运行 JavaScript（异步）中执行。避免同时编辑或同步。拒绝外来脚本。保存相互独立，部分成功后先停下保留报告并核查，不能重跑旧脚本。

```sh
python -B scripts/scholar.py verify PRIVATE/after.json PRIVATE/profile.json PRIVATE/batch.json
```

Use a fresh snapshot with --storage for PDF checks. Verify detects outstanding additions, not translation quality, exact note content or cloud sync.<br>
使用新快照，核验 PDF 时带 --storage。verify 检查有无待新增项，译文、笔记正文和云同步需另行核对。
