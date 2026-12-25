# Zotero Scholar

[English](README.md) · **简体中文**　｜　[安装与使用](docs/guide.md) · [五个学科示例](examples/README.md) · [测试报告](docs/test-report.md)

**把论文放进合适的 Zotero 分类，沿用你的标签，写一条下次检索时看得懂的简介。**

Zotero Scholar 是一个给 Codex 使用的文献整理 Skill。上传 PDF，告诉它你在研究什么。它会对照你的研究方向和已有分类，逐篇列出归档理由、需要新增的内容，以及还拿不准的地方。你可以只看建议，全程不改动 Zotero。

`v0.1.2 预览版` · Zotero 个人库 · Python 3.10+ · 中英文 · [MIT 许可](LICENSE.zh-CN.md)

## 整理一篇论文，会得到什么？

假设你在研究城市公共空间，分类里有 **Streets（街道）** 和 **Mobility（出行）**。你上传了一篇关于步行路线遮阴的论文。标题里有“步行”，要不要同时归到“出行”？

下面是[虚构案例](examples/cities/batch.json)的归档预览。

> **Measuring shade on walking routes** · Lee，2025  
> 复用已有条目 · 新增 1 个分类归属、4 个标签和 1 条子笔记 · 不复制 PDF
>
> **分类**　保留 `Cities`，加入 `Cities → Streets`。论文测量了遮阴情况，步行路线只是取样地点。作者没有研究人们为什么选择这条路线，因此暂不加入 `Mobility`。
>
> **标签**　沿用已有的 `Walking`。将同义词 `Pedestrian Travel` 映射到它。新增 `Shade`、`Thermal Comfort`、`Field Survey` 和 `Urban Design`。
>
> **简介**　A one-district survey measured afternoon shade on walking routes. Morning conditions were not observed.
>
> 研究在一个城区调查了步行路线的午后遮阴情况，未观测早晨时段。
>
> **依据**　方法见 PDF 第 2 页，研究局限见第 5 页。

如果论文既发布了可复用的数据集，又提出了独立的评测方法，就可以同时归入“数据集”和“评测方法”。如果预印本首页列出了正式发表版的 DOI，助手会提示你核对版本，暂缓归档。

## 选一种方式开始

### 只想先看效果

下载完整仓库，在仓库根目录运行以下命令。只需 Python，无需安装 Zotero、登录 AI 账号或联网。

```sh
python -B examples/demo.py
```

命令会校验五份预先写好的方案，覆盖城市研究、临床研究方法、计算机科学、历史学和生态学。[查看案例和完整预览命令](examples/README.md)

### 用自己的论文试一次

1. **安装 Skill**　解压独立安装包，或从仓库复制 [`skills/zotero-scholar`](skills/zotero-scholar)。将整个 `zotero-scholar` 文件夹放入 Codex 的技能目录。默认路径如下。已设置 `CODEX_HOME` 时使用其下的 `skills`。
2. **准备 PDF**　用 Poppler 的 `pdftotext` 或 `python -m pip install pypdf` 提取文字。扫描件需要另行核对原页或做 OCR。
3. **打开新对话**　上传一到三篇论文，说明研究问题。可以直接复制下面的提示词。只提供论文时会得到建议。若需要匹配真实条目和分类，请另提供可信的本地备份路径或[私有快照](skills/zotero-scholar/references/workflow.md)。

| 系统 | 安装后应能找到 |
|---|---|
| Windows | `%USERPROFILE%\.codex\skills\zotero-scholar\SKILL.md` |
| macOS / Linux | `~/.codex/skills/zotero-scholar/SKILL.md` |

```text
用 $zotero-scholar 预览这批论文。我在研究城市公共空间的热舒适性，
目标分类是 Cities。先列出疑似重复和版本存疑的论文。
其余逐篇说明主分类和交叉分类的依据，尽量沿用已有标签。
每篇写一条英中双语简介，保留研究限制，另列原文页码。
只预览，不新建分类，不导出写入脚本，不修改 Zotero。
```

从 v0.1.1 升级时，请用新快照重新运行 `init`，再迁移偏好。新版会核对分类键、名称和父级，防止沿用已失效的归档方案。[升级步骤](docs/guide.md)

## 怎样适应不同研究方向？

| 你关心的问题 | 默认处理方式 |
|---|---|
| 一篇论文能放几个分类？ | 通常 1–2 个，最多 3 个子分类。保留原有归属。同一条目可出现在多个分类中。 |
| 现有分类都不合适怎么办？ | 相关文献先留在根分类。均衡模式要求至少 3 项独立研究、2 个不同的第一作者姓氏或机构，逐项排除已有分类，再单独批准新名称。保守模式禁止新建。 |
| 标签会越来越乱吗？ | 默认建议 5–7 个。区分本篇已有、分类树内复用和首次出现的词。按研究方向维护同义词，保留原标签。 |
| 简介能只写中文吗？ | 可以。默认一条子笔记，英文在前，中文在后，每种语言最多 200 字符。支持[六种笔记格式](skills/zotero-scholar/references/notes.md)，保留个人笔记。 |
| 能整理已经入库的论文吗？ | 可以。可先查找共用 DOI、仅归入根分类、缺少标签或简介的条目，再分批预览。已有简介按标题前缀识别，特殊命名需自行核对。 |

## 哪一步会改动 Zotero？

**预览和导出都不会写入文献库。** 助手负责阅读与判断，本地命令行工具负责检查方案。每批最多预览 100 篇。导出需要审阅凭据和备份确认，每批限 1–10 篇有变化的文献。工具不会替你备份。

只有你亲自在 Zotero 内运行并确认导出的 JavaScript，才会执行追加操作。**写入功能仍处于实验阶段，仅在模拟客户端中测试过。** 各次保存相互独立，中途失败可能已写入部分内容。请先用独立测试库试验，遇到错误时停止并核对报告。[备份与恢复](docs/guide.md) · [安全说明](SECURITY.md)

**数据范围**　快照包含整个个人库的元数据，包括回收站条目标识，不含笔记正文。可用 `--storage-root` 限制附件指纹核验范围。命令行工具不联网，AI 客户端可能远程处理上传内容。请把快照、提取的全文和报告放在仓库之外。[隐私说明](PRIVACY.md)

---

[分类规则](skills/zotero-scholar/references/decisions.md) · [命令参考](skills/zotero-scholar/references/workflow.md) · [技术架构](docs/architecture.md) · [更新记录](CHANGELOG.md) · [参与开发](CONTRIBUTING.md) · [引用本项目](CITATION.cff)

本项目由社区独立开发，与 Zotero 官方无隶属关系。
