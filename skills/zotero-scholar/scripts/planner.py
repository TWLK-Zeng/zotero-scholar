"""Domain-neutral review rules. No file or database mutations."""
import difflib
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import unquote
from collections import Counter
from library import require, pdf_hash, subtree, audit

KINDS = {"journalArticle", "preprint", "conferencePaper", "report", "bookSection", "thesis", "book"}
FIELDS = {"publicationTitle", "volume", "issue", "publisher", "pages", "abstractNote", "language",
          "repository", "conferenceName", "proceedingsTitle", "bookTitle", "institution", "university",
          "place", "ISBN", "ISSN", "journalAbbreviation", "url", "edition", "reportNumber"}
MODES = {"minimal": (3, 4), "standard": (5, 7), "detailed": (8, 12)}


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def title(s):
    # Keep meaningful symbols, e.g. C++ vs C#. 保留影响题意的符号。
    return "".join(c for c in norm(s) if c.isalnum() or c in "+#<>=±")


def doi(s):
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", unquote(s.strip()).lower())


def similar(a, b):
    if not a or not b or min(len(a), len(b)) < .8 * max(len(a), len(b)):
        return False
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= .91


def string(s, n=5000):
    return isinstance(s, str) and 0 < len(s.strip()) <= n and s == s.strip() and "\0" not in s


def tree(snapshot, root):
    return {k: dict(snapshot["collections"][k]) for k in [root, *subtree(snapshot, root)]}


def profile(snapshot, root):
    info = audit(snapshot, root)
    return dict(schema=1, root=root, name=info["name"], topic="", language="en+zh",
                policy="balanced", maxCollections=3, density="standard", noteLimit=200,
                aliases={}, vocabulary=[t for t, _ in info["vocabulary"][:150]],
                tree=tree(snapshot, root), scope={x["key"]: x["path"] for x in info["folders"]})


def validate_profile(s, p):
    require(s["schema"] == p["schema"] == 1, "Unknown data version / 数据版本不兼容")
    require(p["policy"] in ("balanced", "conservative"), "Unknown policy / 分类策略无效")
    require(p["density"] in MODES and type(p["maxCollections"]) is int and
            1 <= p["maxCollections"] <= 3, "Invalid profile bounds / 标签密度或分类数量设置无效")
    require(type(p["noteLimit"]) is int and 40 <= p["noteLimit"] <= 12000
            and string(p["language"]), "Invalid note preferences / 笔记选项无效")
    require(p["name"] == s["collections"][p["root"]]["name"], "Profile root changed / 配置与根分类不匹配")
    paths = subtree(s, p["root"])
    require("tree" in p, "Legacy profile. Run init and review your preferences / 旧配置需重新运行 init 并核对偏好")
    require(p["tree"] == tree(s, p["root"]) and set(p["scope"]).issubset(paths),
            "Collection tree changed. Refresh the profile / 分类树已变化，请刷新配置")
    require(isinstance(p["aliases"], dict) and isinstance(p["vocabulary"], list), "Invalid vocabulary / 词表格式错误")
    require(len({norm(k) for k in p["aliases"]}) == len(p["aliases"]), "Ambiguous alias definitions / 别名定义冲突")
    require(all(string(k,100) and string(v,100) for k,v in p["aliases"].items()), "Invalid alias / 别名无效")
    require(all(string(v,255) for v in p["vocabulary"]), "Invalid vocabulary / 词表格式错误")
    require(isinstance(p["scope"], dict) and all(string(v) for v in p["scope"].values()),
            "Invalid collection scope / 分类范围无效")


def canonicalizer(cfg):
    links = {norm(k): v for k, v in cfg["aliases"].items()}

    def canonical(value):
        seen = set()
        while norm(value) in links:
            k = norm(value)
            require(k not in seen, "Circular tag alias / 标签别名循环")
            seen.add(k)
            value = links[k]
            if norm(value) == k:
                break
        return value

    for key in links:
        canonical(key)
    return canonical


def first(p):
    a = p["authors"][0]
    return a.get("name") or a["lastName"]


def clean(p, cfg, vocab, canonical):
    allowed = set("title authors year kind doi fields tags summary short evidence reason folders pdf sha256 existingKey".split())
    require(not set(p) - allowed, "Unknown paper fields / 存在不支持的论文字段")
    require("existingKey" not in p or string(p["existingKey"], 64), "Empty key / 条目键为空")
    require(string(p["title"], 1500) and (len(title(p["title"])) >= 3 or
            re.fullmatch(r"[\u3400-\u9fff]{2}", title(p["title"]))), "Check the paper title / 请核对题名")
    require(p["kind"] in KINDS and re.fullmatch(r"(?:1[5-9]|20)\d\d", str(p["year"])), "Check type/year / 请核对类型与年份")
    require(isinstance(p["authors"], list) and p["authors"], "Missing creators / 缺少作者")
    for a in p["authors"]:
        require((set(a) == {"name"} and string(a["name"], 300)) or
                (set(a) == {"firstName", "lastName"} and string(a["lastName"], 200)
                 and isinstance(a["firstName"], str)), "Invalid author / 作者格式错误")
    fields = p.get("fields", {})
    require(set(fields) <= FIELDS and all(string(v, 50000) for v in fields.values()), "Invalid metadata / 元数据无效")
    if "url" in fields:
        require(re.fullmatch(r"https?://[^\s]+", fields["url"]), "Use an HTTP(S) publication URL / 请使用 HTTP 或 HTTPS 出版链接")
    ref = doi(p.get("doi", ""))
    require(not ref or re.fullmatch(r"10\.\d{4,9}/[^\s<>]+", ref), "Invalid DOI / 请核对 DOI")
    limit = cfg["noteLimit"]
    require(string(p["summary"], 2*limit+2) and string(p["short"], 65), "Check summary and short title / 请核对简介与短题")
    if cfg["language"] == "en+zh":
        parts = p["summary"].split("\n\n", 1)
        require(len(parts) == 2 and all(string(x, limit) for x in parts)
                and re.search("[A-Za-z]", parts[0]) and re.search("[\u3400-\u9fff]", parts[1]),
                "Use English, a blank line and Chinese within the per-language limit / 英文与中文间空一行，每种语言分别限长")
    else:
        require(len(p["summary"]) <= limit, "Check summary and short title / 请核对简介与短题")
    require(string(p["evidence"]) and string(p["reason"]), "Cite evidence and explain filing / 请给出原文依据与分类理由")
    lo, hi = MODES[cfg["density"]]
    require(isinstance(p["tags"], list) and lo <= len(p["tags"]) <= hi, "Invalid tag count / 标签数量不合要求")
    require(all(string(t, 100) and not re.search(r"[;\r\n<>]", t) for t in p["tags"]), "Invalid tag / 标签无效")
    labels = [canonical(t) for t in p["tags"]]
    labels = [vocab.setdefault(norm(t), t) for t in labels]
    require(all(string(t, 100) and not re.search(r"[;\r\n<>]", t) for t in labels), "Invalid vocabulary / 词表格式错误")
    require(len(set(map(norm, labels))) == len(labels), "Duplicate tag or alias / 标签或别名重复")
    require(isinstance(p["folders"], list) and len(set(p["folders"])) == len(p["folders"]), "Invalid folders / 文件夹列表无效")
    if p.get("pdf"):
        file = Path(p["pdf"])
        require(file.is_absolute() and file.resolve() == file and not str(file).startswith(("//", "\\\\")),
                "Use the resolved absolute local PDF path / 请使用真实本地 PDF 绝对路径")
        require(pdf_hash(file) == p["sha256"], "PDF content changed / PDF 内容已变化")
    else:
        require(p.get("existingKey") and not p.get("sha256"), "New records need a verified PDF / 新条目需要已核对的 PDF")
    return dict(p, tags=labels, doi=ref, year=str(p["year"]))


def match(p, s):
    t, ref, h = title(p["title"]), p["doi"], p.get("sha256")
    require(not h or h not in s["otherHashes"], "PDF matches an unfiled or deleted attachment / 匹配独立或已删除的附件")
    hits = []
    deleted = []
    for r in s["records"]:
        rt = title(r["title"])
        by_doi = bool(ref and ref == doi(r["doi"]))
        by_file = bool(h and h in r["pdfs"])
        chosen = p.get("existingKey") == r["key"]
        if rt != t and not (by_doi or by_file or chosen):
            require(not similar(t, rt), "Similar title or version / 标题或版本相似: " + r["key"])
            continue
        require(p["kind"] == r["kind"] and t == rt, "Metadata or version conflict / 元数据或版本冲突: " + r["key"])
        require(not (ref and r["doi"] and not by_doi), "Conflicting DOI / DOI 冲突: " + r["key"])
        require((not r["year"] or p["year"] == r["year"]) and
                (not r["first"] or title(first(p)) == title(r["first"])),
                "Conflicting first author or year / 第一作者或年份冲突: " + r["key"])
        require(by_doi or by_file or (r["first"] and r["year"]),
                "Check first author and year / 请核对第一作者与年份: " + r["key"])
        if r["deleted"]:
            deleted.append(by_doi and not by_file)
        else:
            hits.append(r)
    require(len(hits) <= 1, "Multiple live records / 匹配多个有效条目")
    rec = hits[0] if hits else None
    if deleted:
        require(all(deleted) and rec and ref == doi(rec["doi"]) and h and h in rec["pdfs"],
                "Check the trash before filing / 请先核查回收站")
    if p.get("existingKey"):
        require(rec and rec["key"] == p["existingKey"], "Existing key mismatch / 已有条目键不匹配")
    elif rec:
        require((ref and doi(rec["doi"]) == ref) or (h and h in rec["pdfs"]),
                "Verify the full authors and specify existingKey / 请核对完整作者后指定 existingKey")
    if rec and h and rec["pdfs"]:
        require(h in rec["pdfs"], "Existing PDF differs or is unverified. Inspect or use --storage. / 已有 PDF 不同或尚未核验，请检查或使用 --storage。")
    return rec


def gate(s, cfg, topic, group):
    paths = subtree(s, cfg["root"])
    require(cfg["policy"] == "balanced" and isinstance(topic, dict), "New collections disabled / 禁止新建分类")
    require(len(group) >= 3 and len({title(first(p)) for p, _ in group}) >= 2,
            "Need three independent studies and two first-author surnames / 至少需要三项独立研究和两个不同的第一作者姓氏或机构")
    require(all(not r or (cfg["root"] in r["collections"] and not set(r["collections"]) & paths.keys())
                for p, r in group), "Only new or root-only papers may support a proposal / 候选论文须为新文献或仅在根分类")
    require(all(string(topic[k]) and len(topic[k]) >= 15 for k in ("scope", "boundary", "whyNotTags", "independence")),
            "Incomplete topic justification / 新分类依据不完整")
    require(set(topic["excluded"]) == paths.keys() and all(string(x) and len(x) >= 10 for x in topic["excluded"].values()),
            "Explain exclusions for every descendant key / 请逐项说明排除各级子分类的原因")
    name = topic["name"]
    require(string(name, 80) and not re.search(r"[/\\\r\n]", name), "Invalid name / 名称无效")
    prefix = re.compile(r"^(\d{1,3})([.、):_-]\s*|\s+)")
    def stem(x):
        x = re.sub(r"^(?:\([0-9]+\)|[一二三四五六七八九十百]+[、.])\s*", "", norm(x))
        return title(prefix.sub("", x))
    require(stem(name) not in {"other", "others", "general", "misc", "miscellaneous", "uncategorized",
                              "unclassified", "pending", "catchall", "其他", "其它", "通用", "综合",
                              "杂项", "未归类", "未分类", "待归类", "待分类", "其他文献", "其它文献"}, "Catch-all name / 禁止使用笼统分类名")
    require(len(stem(name)) >= (2 if re.search("[\u3400-\u9fff]",name) else 5), "Invalid name / 名称无效")
    require(stem(name) != stem(cfg["name"]), "Overlapping collection name / 分类名称重叠")
    require(not any(similar(stem(name), stem(s["collections"][k]["name"])) for k in paths),
            "Overlapping collection name / 分类名称重叠")
    labels = list(cfg["vocabulary"]) + list(cfg["aliases"]) + list(cfg["aliases"].values())
    labels.extend(t for p, _ in group for t in p["tags"])
    labels.extend(t for r in s["records"] if not r["deleted"] and
                  set(r["collections"]).intersection({cfg["root"], *paths}) for t in r["tags"])
    require(stem(name) not in {stem(t) for t in labels}, "Prefer an existing tag / 优先使用已有标签")
    direct = [v for v in s["collections"].values() if v["parent"] == cfg["root"]]
    prefixes = [prefix.match(norm(v["name"])) for v in direct]
    require(bool(direct), "Create the initial taxonomy first / 请先建立初始分类")
    if any(prefixes):
        require(all(prefixes) and len({int(m[1]) for m in prefixes}) == len(prefixes)
                and len({m[2] for m in prefixes}) == 1,
                "Mixed or repeated numbering / 编号混用或重复")
        width = max(len(m[1]) for m in prefixes)
        expected = str(max(int(m[1]) for m in prefixes) + 1).zfill(width) + prefixes[0][2]
        require(norm(name).startswith(expected), "Follow existing numbering / 请延续原有编号")
    return name


def plan(s, cfg, data):
    validate_profile(s, cfg)
    require(set(data) <= {"papers", "proposal"} and 0 < len(data["papers"]) <= 100, "Review 1–100 papers / 每批预览 1 至 100 篇")
    root = cfg["root"]
    require(s.get("storageRoot") in (None, root),
            "PDF checks cover a different root / 附件核验范围与目标根分类不符")
    paths = subtree(s, root)
    canonical = canonicalizer(cfg)
    vocab = {}
    for r in s["records"]:
        if not r["deleted"] and (root in r["collections"] or paths.keys() & set(r["collections"])):
            for tag in r["tags"]:
                vocab.setdefault(norm(tag), tag)
    library_tags = {norm(canonical(t)) for t in vocab.values()}
    for t in cfg["vocabulary"]:
        vocab.setdefault(norm(t), t)
    group, seen, decisions = [], [], []
    for index, raw in enumerate(data["papers"], 1):
        try:
            p = clean(raw, cfg, vocab, canonical)
            rec = match(p, s)
        except (KeyError, TypeError, ValueError, AttributeError, OSError) as e:
            raise ValueError(f"Paper / 文献 #{index} — {e}") from e
        key = rec["key"] if rec else None
        t, ref, h = title(p["title"]), p["doi"], p.get("sha256")
        for t0, d0, h0, k0 in seen:
            require(not (similar(t, t0) or (ref and ref == d0) or (h and h == h0) or (key and key == k0)),
                    "Duplicate or related papers in batch / 批次中有重复或关联版本")
        seen.append((t, ref, h, key))
        old = set(rec["collections"]) if rec else set()
        folders = p["folders"]
        if "@new" in folders:
            require(folders == ["@new"], "Proposals cannot have an existing match / 新分类候选不能兼有现成分类")
            group.append((p, rec))
        else:
            require(set(folders) <= paths.keys(), "Unknown or out-of-scope collection key / 分类键不存在或超出范围")
        retained = old & paths.keys()
        require(len(set(folders) | retained) <= max(len(retained), cfg["maxCollections"]),
                "Too many memberships including current ones / 包含原有分类后归属过多")
        tags = {norm(canonical(v)): v for v in rec["tags"]} if rec else {}
        add = dict(collections=[k for k in [root, *folders] if k not in old],
                   tags=[x for x in p["tags"] if norm(x) not in tags],
                   note=not (rec and rec["note"]), pdf=bool(h and not (rec and rec["pdfs"])))
        tag_review = dict(onItem=[tags[norm(t)] for t in p["tags"] if norm(t) in tags],
                          reused=[t for t in add["tags"] if norm(t) in library_tags],
                          newToRoot=[t for t in add["tags"] if norm(t) not in library_tags])
        decisions.append(dict(key=key, paper=p, add=add, baseline=rec, tagReview=tag_review,
                              status="new" if not key else ("update" if any(add.values()) else "unchanged")))
    require(bool(group) == ("proposal" in data), "Unexpected or missing proposal / 新分类提案多余或缺失")
    new = gate(s, cfg, data["proposal"], group) if group else None
    additions = dict(memberships=sum(len(d["add"]["collections"]) for d in decisions),
                     tags=sum(len(d["add"]["tags"]) for d in decisions),
                     notes=sum(d["add"]["note"] for d in decisions),
                     pdfs=sum(d["add"]["pdf"] for d in decisions))
    out = dict(root=root, name=cfg["name"], language=cfg["language"], paths=paths, category=new, proposal=data.get("proposal"),
               additions=additions, tree=cfg["tree"],
               decisions=decisions, counts=dict(Counter(a["status"] for a in decisions)))
    # Bind review to this exact input, inventory, policy and decisions.
    out["token"] = hashlib.sha256(json.dumps([s, cfg, data, out], sort_keys=True,
                                             allow_nan=False).encode()).hexdigest()
    return out
