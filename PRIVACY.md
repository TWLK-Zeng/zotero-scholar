# Privacy · 隐私

Use `--storage-root ROOTKEY` with `--storage` to restrict PDF reads to the chosen subtree. This leaves the personal library metadata scope unchanged. Without `--storage`, snapshot reads no PDF files.<br>
将 `--storage-root ROOTKEY` 与 `--storage` 搭配使用，仅核对指定分类树内的 PDF。个人库元数据的读取范围保持不变。省略 `--storage` 时，快照命令不会读取 PDF 文件。

The CLI does not contact the network or collect telemetry. It makes a temporary local database and WAL copy. Deleted temporary files are not securely erased. The snapshot covers the entire personal library, including trashed identities, tags and keys. Group records, note bodies and PDF contents are omitted. Optional --storage reads available managed PDFs for hashing.

命令行工具不联网、不收集遥测数据。它会制作数据库及 WAL 的本地临时副本，删除不等于安全擦除。快照涵盖整个个人库，含回收站标识、标签和键，不收录群组条目、笔记正文或 PDF 内容。可选 --storage 会读取可用托管 PDF 计算指纹。

Keep snapshots, extracted full text, profiles, reports and generated scripts outside the repository. Use a private folder. AI hosts may process uploads and tool results remotely. Check retention rules before handling unpublished material. The tool never changes sync preferences. The desktop client may sync new content.

快照、提取全文、配置、报告和导出脚本应存于仓库外的私有目录。AI 客户端可能远程处理上传资料和工具结果。处理未公开稿件前检查保留政策。工具不更改同步设置，桌面客户端仍可能同步新增内容。
