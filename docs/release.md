# Release checklist · 发布清单

1. Unpack the repository ZIP into an empty directory. Review the name, MIT license, contributor credit and CITATION.cff.<br>
   将仓库包解压到空目录，确认项目名称、MIT 许可、署名与引用信息。
2. Inspect hidden files. Exclude all real papers, database copies, profiles, exports, tokens and local paths.<br>
   检查隐藏文件，排除真实论文、数据库副本、私人配置、导出文件、密钥与本机路径。
3. Run the following from the repository root. Review the staged diff before publishing.<br>
   在仓库根目录运行以下命令，发布前审阅暂存差异。

```sh
python -B -m unittest discover -s tests -v
python -B examples/demo.py
git init -b main
git add README.md README.zh-CN.md LICENSE LICENSE.zh-CN.md CITATION.cff CHANGELOG.md CONTRIBUTING.md PRIVACY.md SECURITY.md .gitignore .github docs examples skills tests
git diff --cached --check
git diff --cached --stat
git diff --cached
```

After deciding to publish, create an empty repository and use its actual URL.<br>
决定公开后，创建空仓库并替换下方远程地址。

```sh
git commit -m "Zotero Scholar 0.1.2 preview"
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
```

Verify both README pages and CI results. Keep the preview label until real-client tests pass.<br>
检查两种语言的首页和 CI 结果。完成真实客户端验证前保留预览版标识。
