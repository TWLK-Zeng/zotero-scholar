# Evaluation · 评估

Run `python -B -m unittest discover -s tests -v` and `python -B examples/demo.py` from the repository root. Python 3.10+ is required. Node.js 20+ runs the mock client. A skipped mock does not establish compatibility. All fixtures are fictional.

在仓库根目录运行以上两条命令。需 Python 3.10+，模拟客户端需 Node.js 20+。跳过测试不能证明兼容。测试材料全部虚构。

| Review / 评估项 | Method / 方法 |
|---|---|
| Classification / 分类 | Compare predicted folder pairs with independent labels. Track omissions and unnecessary folders. / 对照独立标注，记录漏分和多余分类。 |
| Identity / 身份 | Count false reuse, missed matches and correct holds separately. / 分别统计误复用、漏配与正确搁置。 |
| Summary / 简介 | Verify every quantitative claim on the cited page and compare both languages. / 对照原页，核验双语数字、单位与限制。 |
| Tags / 标签 | Check aliases, missed terms and weak terms. / 核对别名、遗漏与弱关联词。 |

Before claiming native support, use a disposable profile and record actual client and OS versions. Test cancellation, an imported PDF, a bilingual note, a group author, preservation of old tags and notes, stale data rejection, interruptions and a fresh verification. Keep all versions of one study in the same evaluation split.

宣称原生兼容前，用独立环境记录客户端及系统版本。测试取消、PDF 导入、双语笔记、机构作者、旧标签与笔记保留、过期数据拦截、中断和新快照复核。评估时同一研究的多个版本应划入同一组。
