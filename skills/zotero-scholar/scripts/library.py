"""Read local files. Never connect SQLite to a user's original database."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tempfile
import unicodedata
from contextlib import closing
from collections import Counter


def require(test, message):
    if not test:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"Duplicate JSON key / JSON 键重复: {k}")
        result[k] = v
    return result


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def save(path, value):
    # Never overwrite even a previous draft.
    p = Path(path)
    p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with p.open("x", encoding="utf-8") as f:
        f.write(value if isinstance(value, str) else encode(value))


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def pdf_hash(p):
    require(p.is_file() and p.suffix.lower() == ".pdf", "Select an existing local PDF / 请选择本地已有的 PDF")
    with p.open("rb") as f:
        require(b"%PDF-" in f.read(1024), "Invalid PDF header / PDF 文件头无效")
    return digest(p)


def doi_candidates(pages):
    """Return leads for human review. Never replace a bibliographic DOI."""
    result = {}
    for page in pages[:2]:
        for hit in re.finditer(r"(?<!\d)10\.\d{4,9}/[^\s<>]+", page, re.I):
            value = hit[0].rstrip(".,;:，。；：”’\"'")
            for left, right in (("(", ")"), ("[", "]"), ("（", "）")):
                while value.endswith(right) and value.count(right) > value.count(left):
                    value = value[:-1].rstrip(".,;:，。；：")
            if value.endswith("/") or "/-/" in value or re.search(r"/suppl/doi:$", page[max(0, hit.start()-16):hit.start()], re.I):
                continue
            result.setdefault(value.casefold(), value)
            if len(result) == 5:
                return list(result.values())
    return list(result.values())


def restore_hyphens(pages, raw):
    # Only repair a split when both text streams agree apart from the hyphen.
    for m in re.finditer(r"10\.\d{4,9}/[^\s<>]+-\n[ \t]*[\w.()/-]+", raw, re.I):
        left, right = m[0].split("\n")
        right = right.strip().rstrip(".,;:")
        if right:
            pages = [s.replace(left[:-1] + right, left + right) for s in pages]
    return pages


def version_flags(front):
    # A pointer to another edition can look like the DOI of this PDF.
    text = " ".join(" ".join(front).casefold().split())
    flags = []
    if re.search(r"\b(?:this (?:manuscript|paper|article) is (?:a |an )?(?:\S+ ){0,3}preprint|"
                 r"preprint (?:submitted to|posted on)|accepted manuscript|author accepted version)\b"
                 r"|本文为预印本|作者接受稿", text):
        flags.append("Check manuscript version / 请核对稿件版本")
    if re.search(r"(?:link to (?:the )?published version|version of record (?:is )?(?:at|available)|"
                 r"published version (?:is )?(?:at|available)|正式出版版本链接|正式版链接)", text):
        flags.append("Possible DOI for a different version / DOI 可能指向另一版本")
    return flags


def extract(p, folder):
    p = Path(p).resolve(strict=True)
    sha = pdf_hash(p)
    if shutil.which("pdftotext"):
        def poppler(*options):
            result = subprocess.run(["pdftotext", "-enc", "UTF-8", *options, str(p), "-"],
                                    timeout=150, capture_output=True, check=True)
            return result.stdout.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
        pages = poppler().split("\f")
        if pages and not pages[-1].strip():
            pages.pop()
        front = pages[:2]
        if doi_candidates(front):
            try:
                front = restore_hyphens(front, poppler("-raw", "-l", "2"))
            except (OSError, subprocess.SubprocessError):
                pass  # Optional cross-check. 原始文本复核为可选步骤。
    else:
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise ValueError("Install Poppler pdftotext or optional pypdf / 需要 Poppler 的 pdftotext 或 pypdf") from e
        pages = [page.extract_text() or "" for page in PdfReader(p).pages]
        front = pages[:2]
    require(sha == digest(p), "PDF changed during extraction / 提取时 PDF 已变化")
    contents = "\n".join(f"\n--- PDF page / PDF 页 {i} ---\n{page}" for i, page in enumerate(pages, 1))
    out = Path(folder) / (sha + ".txt")
    if not out.exists():
        save(out, contents)
    else:
        require(out.read_text(encoding="utf-8") == contents, "Existing extraction differs / 已有提取内容不一致")
    return dict(pdf=str(p), sha256=sha, text=str(out), pages=len(pages),
                sparsePages=[n for n, s in enumerate(pages, 1) if len(s.strip()) < 70],
                doiCandidates=doi_candidates(front), versionFlags=version_flags(front))


def inspect_file(path, storage=None, storage_root=None):
    """Copy a quiet database with its WAL. SQLite sees only the disposable copy."""
    source = Path(path).resolve(strict=True)
    wal = Path(str(source) + "-wal")
    journal = Path(str(source) + "-journal")

    def stamp():
        return [(p.stat().st_size, p.stat().st_mtime_ns) if p.is_file() else None
                for p in (source, wal, journal)]

    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "preview.sqlite"
        before = stamp()
        require(not journal.exists(), "Journal present. Use a closed consistent backup. / 存在事务日志，请使用已关闭且一致的备份。")
        shutil.copyfile(source, clone)
        if wal.exists():
            shutil.copyfile(wal, str(clone) + "-wal")
        require(before == stamp(), "Database changed during copy. Retry after closing Zotero. / 复制时数据库发生变化，请退出 Zotero 后重试。")
        with closing(sqlite3.connect(str(clone))) as c:
            c.execute("PRAGMA trusted_schema=OFF")
            c.execute("PRAGMA query_only=ON")
            require(c.execute("PRAGMA quick_check").fetchall() == [("ok",)], "Snapshot failed quick_check / 快照完整性检查失败")
            return inventory(c, Path(storage).resolve(strict=True) if storage else None, storage_root)


def inventory(c, storage, storage_root=None):
    libs = c.execute("SELECT libraryID FROM libraries WHERE type='user'").fetchall()
    require(len(libs) == 1, "Expected exactly one personal library / 需要唯一的个人库")
    lib = libs[0][0]
    folders = {i: (k, name, parent) for i, k, name, parent in c.execute("""
        SELECT collectionID,key,collectionName,parentCollectionID FROM collections
        WHERE libraryID=? AND collectionID NOT IN (SELECT collectionID FROM deletedCollections)""", (lib,))}
    visible = {}
    for i, (k, name, parent) in folders.items():
        seen, cur = set(), i
        while cur in folders:
            require(cur not in seen, "Collection cycle / 分类形成循环")
            seen.add(cur)
            cur = folders[cur][2]
        if cur is None:
            visible[k] = dict(name=name, parent=folders[parent][0] if parent else None)
    raw = c.execute("""
        SELECT i.itemID,i.key,t.typeName,di.itemID IS NOT NULL,
        max(CASE WHEN f.fieldName='title' THEN v.value END),
        max(CASE WHEN f.fieldName='DOI' THEN v.value END),
        max(CASE WHEN f.fieldName='date' THEN v.value END),
        (SELECT lastName FROM itemCreators JOIN creators USING (creatorID)
          WHERE itemID=i.itemID ORDER BY orderIndex LIMIT 1)
        FROM items i JOIN itemTypes t USING(itemTypeID) LEFT JOIN deletedItems di USING(itemID)
        LEFT JOIN itemData USING(itemID) LEFT JOIN fields f USING(fieldID)
        LEFT JOIN itemDataValues v USING(valueID) WHERE i.libraryID=?
        AND t.typeName NOT IN ('attachment','note','annotation') GROUP BY i.itemID""", (lib,))
    records = {}
    for i, k, kind, deleted, title, ref, date, surname in raw:
        year = re.search(r"(?<!\d)(?:1[5-9]|20)\d{2}(?!\d)", unicodedata.normalize("NFKC", str(date)))
        records[i] = dict(key=k, kind=kind, deleted=bool(deleted), title=str(title or ""),
                          doi=str(ref or ""), year=year[0] if year else "", first=surname or "",
                          collections=[], tags=[], note=False, pdfs=[])
    for i, col in c.execute("SELECT itemID,collectionID FROM collectionItems"):
        if i in records and col in folders and folders[col][0] in visible:
            records[i]["collections"].append(folders[col][0])
    for i, tag in c.execute("SELECT itemID,name FROM itemTags JOIN tags USING(tagID)"):
        if i in records:
            records[i]["tags"].append(tag)
    for i, title in c.execute("""SELECT parentItemID,title FROM itemNotes
            WHERE itemID NOT IN (SELECT itemID FROM deletedItems)"""):
        if i in records and (title or "").strip().casefold().startswith((
                "scholar summary", "paper summary", "文献简介", "文献摘要", "文獻簡介", "文獻摘要")):
            records[i]["note"] = True
    eligible = None
    if storage_root is not None:
        require(storage is not None, "--storage-root requires --storage / 限定附件范围需提供 --storage")
        keys = {storage_root, *subtree({"collections": visible}, storage_root)}
        eligible = {i for i, r in records.items() if not r["deleted"] and keys.intersection(r["collections"])}
    orphans = []
    for parent, key, path, deleted in c.execute("""
            SELECT parentItemID,key,path,d.itemID FROM itemAttachments a JOIN items i USING(itemID)
            LEFT JOIN deletedItems d USING(itemID) WHERE i.libraryID=?
            AND (contentType='application/pdf' OR lower(path) LIKE '%.pdf')""", (lib,)):
        h = None
        allowed = eligible is None or (parent in eligible and deleted is None)
        if allowed and storage and re.fullmatch(r"[A-Z0-9]{8}", key) and (path or "").startswith("storage:"):
            name = path[8:]
            if name and not re.search(r"[/\\:]", name) and name not in (".", ".."):
                file = (storage / key / name).resolve()
                if file.is_relative_to(storage) and file.is_file():
                    h = digest(file)
        if parent in records and deleted is None:
            records[parent]["pdfs"].append(h)
        elif h:
            orphans.append(h)
    return dict(schema=1, collections=visible, records=list(records.values()), otherHashes=orphans,
                storageRoot=storage_root, storageChecked=storage is not None)


def subtree(snapshot, root):
    cols = snapshot["collections"]
    require(root in cols, "Unknown root key / 根分类键无效")
    paths = {}

    def visit(key, prefix):
        for k, c in sorted(cols.items()):
            if c["parent"] == key:
                require(k not in paths, "Cycle in collection tree / 分类层级存在循环")
                paths[k] = prefix + c["name"]
                visit(k, paths[k] + " / ")

    visit(root, "")
    return paths


def audit(snapshot, root):
    tree = subtree(snapshot, root)
    rows = [r for r in snapshot["records"] if not r["deleted"]
            and set(r["collections"]).intersection({root, *tree})]
    vocabulary = Counter(tag for r in rows for tag in r["tags"])
    by_doi = {}
    for r in rows:
        if r["doi"].strip():
            key = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", r["doi"].strip().lower())
            by_doi.setdefault(key, []).append(r["key"])
    return dict(name=snapshot["collections"][root]["name"], papers=len(rows),
                sharedDOIs={k: v for k, v in by_doi.items() if len(v) > 1},
                missingTags=[r["key"] for r in rows if not r["tags"]],
                folders=[dict(key=k, path=v, count=sum(k in r["collections"] for r in rows),
                              samples=[r["title"] for r in rows if k in r["collections"]][:3])
                         for k, v in tree.items()],
                rootOnly=[r["key"] for r in rows if not set(r["collections"]).intersection(tree)],
                missingDOI=[r["key"] for r in rows if not r["doi"]],
                missingPDF=[r["key"] for r in rows if not r["pdfs"]],
                unverifiedPDF=[r["key"] for r in rows if None in r["pdfs"]],
                missingSummary=[r["key"] for r in rows if not r["note"]],
                vocabulary=vocabulary.most_common())
