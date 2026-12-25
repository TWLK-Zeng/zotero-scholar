# Changes · 更新记录

## 0.1.2 · Preview / 预览版

- Check both opening pages for distinct DOI candidates and flag possible manuscript versions.<br>
  检查前两页的 DOI 候选，去重并提示可能的稿件版本差异。
- Limit attachment hashing by collection and separate missing from unverified attachments. Show batch totals.<br>
  可按分类限定附件核验，区分无附件与未核验附件，汇总每批新增内容。
- Separate tags already on a paper, terms used elsewhere in the subtree and proposed new terms.<br>
  分列本篇已有、分类树内复用和该范围首次出现的标签。
- Detect renamed or moved collections by key, name and parent. Regenerate older profiles with `init` and transfer preferences.<br>
  通过分类键、名称和父级检测改名与移动。旧配置需先用 `init` 重新生成，再迁移偏好。

## 0.1.1 · Preview / 预览版

- Bilingual docs, prompts and one English–Chinese note per paper by default.<br>
  双语文档与提示，新配置默认每篇一条英中双语笔记。
- Hold weak matches. Recognize Chinese dates and numbering, reuse mapped tags and detect circular aliases.<br>
  搁置弱匹配，识别中文日期与编号，复用映射标签并检测别名循环。
- Keep original metadata, English JSON keys and single-language profiles.<br>
  保留原始元数据、英文 JSON 键及单语配置兼容性。

## 0.1.0 · Preview / 预览版

Initial local planner and optional desktop handoff.<br>
首版本地规划器与可选桌面写入脚本。
