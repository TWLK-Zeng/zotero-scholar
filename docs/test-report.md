# 0.1.2 validation · 版本验证

| Check / 检查 | Result / 结果 |
|---|---|
| Windows · Python 3.12.4 · Node.js 24.22.3 | 41 tests passed / 41 项测试通过 |
| Offline demo / 离线演示 | Five synthetic plans passed / 五份虚构方案通过 |
| Agent Skill / 技能格式 | Codex validation passed / 通过 Codex 格式校验 |
| Desktop / 桌面端 | Mock only. Live writes unverified. / 仅模拟测试，未在真实客户端写入。 |

Regression tests cover wrapped DOI strings, version notices, limited PDF reads, tag reuse, moved collections, repeated previews and partial saves. The desktop mock checks cancellation and changed records before saving. Examples and test fixtures are fictional.

回归测试覆盖跨行 DOI、版本提示、附件读取范围、标签复用、分类移动、重复预览和部分保存。模拟客户端还检查取消操作及保存前条目变化。仓库中的示例和测试数据均为虚构。

A separate private, read-only rehearsal compared a prior plan with an existing collection. Replaying additions in memory left no pending additions. Reference DOI coverage improved after cleaning punctuation and checking line wraps. One manuscript linked to a different version and was flagged for review. The private data is excluded from this release.

另用私有资料进行只读演练，将已有分类与历史方案对照。仅在内存中模拟新增后，复核未发现重复新增。清理标点和复核断行后，能从更多 PDF 中提取与已知 DOI 一致的候选值。另有一篇稿件链接到其他版本，已提示复核。发布包不含私有数据。

These checks do not measure classification accuracy, translation quality or cloud synchronization. Hosted CI, macOS and Linux remain unverified. [Reproduce the synthetic checks / 复现虚构测试](evaluation.md)<br>
上述检查不衡量分类准确率、翻译质量或云同步。托管 CI、macOS 和 Linux 尚未实测。
