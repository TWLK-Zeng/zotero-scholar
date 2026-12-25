# Synthetic cases · 虚构案例

From the repository root / 在仓库根目录：

```sh
python -B examples/demo.py
python -B skills/zotero-scholar/scripts/scholar.py audit examples/cities/snapshot.json ROOT0001
python -B skills/zotero-scholar/scripts/scholar.py plan examples/cities/snapshot.json examples/cities/profile.json examples/cities/batch.json demo-review.json
```

The Cities preview reuses **Walking**, adds four tags and one folder membership, and proposes a single bilingual note. No file copy or real library is involved. Use another output name for a second run. Never import fictional data into a real library.

城市案例复用 **Walking**，新增四项标签关联和一个分类归属，拟添加一条双语简介。不复制 PDF，也不使用真实文献库。再次运行请更换输出名称。勿把虚构资料导入正式库。

| Field / 学科 | Distinction / 关键判断 |
|---|---|
| Cities / 城市研究 | Shade versus travel choices / 遮阴和出行选择 |
| Clinical methods / 临床方法 | Agreement versus treatment effect / 一致性和疗效 |
| Computing / 计算机科学 | Reusable dataset plus evaluation / 数据和评测均可复用 |
| History / 历史学 | Interpretation versus workforce counts / 史料解读和人数统计 |
| Ecology / 生态学 | A root-only candidate / 暂留根分类的候选文献 |

These cases check structured decisions supplied to the CLI. Titles and tag values are preserved in their source language.<br>
示例检验预先给出的结构化决策。题名和标签值保留来源语言。
