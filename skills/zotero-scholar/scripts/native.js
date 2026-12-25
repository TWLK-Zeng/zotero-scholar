// Zotero Scholar | experimental personal-library bridge / 个人库实验性写入脚本
// Review the embedded data and file paths. Requires Zotero's privileged async console.
// Do not run while syncing or editing. Never replay a partially completed batch.
const plan = JSON.parse(__SCHOLAR_JSON__);
const z = Zotero;
const win = z.getMainWindow();
const lib = z.Libraries.userLibraryID;
const library = z.Libraries.get(lib);
const ensure = (ok, message) => { if (!ok) throw new Error(message); };
const fold = s => String(s || "").normalize("NFKC").toLowerCase().replace(/\s+/g, " ").trim();
const title = s => fold(s).replace(/[^\p{L}\p{N}+#<>=±]/gu, "");
const doi = s => fold(s).replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)/, "");
const escapeHTML = s => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
async function sha(path) {
    const io = typeof IOUtils !== "undefined" ? IOUtils : win.IOUtils;
    ensure(io && win.crypto?.subtle, "File verification unavailable / 无法核验文件");
    const bytes = await io.read(path);
    const hash = await win.crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2,"0")).join("");
}
function checkTree() {
    const root = z.Collections.getByLibraryAndKey(lib, plan.root);
    ensure(root && !root.deleted && root.name === plan.name && root.libraryID === lib, "Wrong root / 根分类不匹配");
    const rootParent = root.parentID ? z.Collections.get(root.parentID) : null;
    ensure((!root.parentID || (rootParent && !rootParent.deleted)) &&
           (rootParent?.key ?? null) === plan.tree[root.key].parent, "Root moved / 根分类已移动");
    const map = new Map([[root.key, root]]);
    function visit(parent, prefix) {
        for (const col of z.Collections.getByParent(parent.id, false, false)) {
            const path = prefix + col.name;
            const expected = plan.tree[col.key];
            ensure(!map.has(col.key) && !col.deleted && expected?.name === col.name &&
                   expected?.parent === parent.key && plan.paths[col.key] === path,
                   "Collection tree changed / 分类结构已改变");
            map.set(col.key, col);
            visit(col, path + " / ");
        }
    }
    visit(root, "");
    ensure(map.size === Object.keys(plan.paths).length + 1, "Collection removed / 分类已移除");
    return map;
}
const same = (x,y) => JSON.stringify([...x].sort()) === JSON.stringify([...y].sort());
async function preflight() {
    ensure(library && library.editable, "Library is not editable / 文献库不可编辑");
    const map = checkTree();
    const all = (await z.Items.getAll(lib, true, true)).filter(x => x.isRegularItem());
    const targets = [];
    for (const row of plan.decisions) {
        const {paper:p, key, add, baseline:b} = row;
        const hits = all.filter(x => title(x.getField("title")) === title(p.title) ||
            (p.doi && doi(x.getField("DOI")) === p.doi));
        const active = hits.filter(x => !x.deleted);
        for (const k of p.folders) ensure(map.has(k) || (k === "@new" && plan.category), "Invalid folder / 分类无效");
        if (add.pdf) {
            ensure(library.filesEditable && /\.pdf$/i.test(p.pdf), "PDF not writable / 无法写入 PDF");
            ensure(await sha(p.pdf) === p.sha256, "Source changed / 源文件已变化");
        }
        if (!key) {
            ensure(!hits.length, "Possible duplicate or previously applied plan / 疑似重复或该计划已执行");
            const test = new z.Item(p.kind);
            test.libraryID = lib;
            test.setField("title", p.title);
            test.setField("date", p.year);
            if (p.doi) test.setField("DOI", p.doi);
            for (const [name,value] of Object.entries(p.fields || {})) test.setField(name,value);
            test.setCreators(p.authors.map(x => x.name
                ? {lastName:x.name,firstName:"",fieldMode:1,creatorType:"author"}
                : {...x,creatorType:"author"}));
            targets.push(test);
            continue;
        }
        ensure(active.length === 1 && active[0].key === key && active[0].libraryID === lib, "Stale target / 目标已变更");
        const item = active[0];
        const creator = item.getCreators()[0];
        const published = fold(item.getField("date", true)).match(/(?<!\d)(?:1[5-9]|20)\d{2}(?!\d)/);
        ensure((!b.first || title(creator?.lastName) === title(b.first)) &&
               (!b.year || published?.[0] === b.year), "Author or year changed / 作者或年份已变化");
        ensure(item.itemTypeID === z.ItemTypes.getID(p.kind) && item.getField("title") === b.title &&
               doi(item.getField("DOI")) === doi(b.doi), "Metadata changed / 元数据已变化");
        ensure(same(item.getCollections().map(id => z.Collections.get(id).key), b.collections) &&
               same(item.getTags().map(x => x.tag), b.tags), "Memberships or tags changed / 分类归属或标签已变化");
        const notes = await z.Items.getAsync(item.getNotes());
        const hasNote = notes.some(n => /^(scholar summary|paper summary|文献简介|文献摘要|文獻簡介|文獻摘要)/i.test(fold(n.getNoteTitle())));
        ensure(hasNote === b.note, "Summary changed / 简介已变化");
        const pdfs = (await z.Items.getAsync(item.getAttachments())).filter(x => x.isPDFAttachment());
        ensure(pdfs.length === b.pdfs.length, "Attachments changed / 附件已变化");
        if (pdfs.length && p.sha256) {
            let equal = false;
            for (const file of pdfs) {
                const path = await file.getFilePathAsync();
                if (path && (await sha(path)) === p.sha256) equal = true;
            }
            ensure(equal, "No matching live PDF / 未找到相同的有效 PDF");
        }
        targets.push(item);
    }
    return {map,targets};
}
await preflight();
const description = plan.decisions.map(r => [
    (r.key ? "Update / 补充 " + r.key : "New / 新增") + " | " + r.paper.title,
    "Add to / 加入分类 " + (r.add.collections.map(k => k === plan.root ? plan.name : plan.paths[k] || plan.category).join(", ") || "—"),
    "Tags / 新增标签 " + (r.add.tags.join(", ") || "—"),
    r.add.note ? "Add summary / 新增简介" : "Keep notes / 保留笔记",
    r.add.pdf ? "Import / 导入 " + r.paper.pdf : "Keep files / 保留附件"
].join("\n")).join("\n\n");
if (!win.confirm("Zotero Scholar | Personal library / 个人库 | " + plan.name +
    (plan.category ? "\nCreate collection / 新建分类 " + plan.category : "") +
    "\n\n" + description + "\n\nApply these additions? No automatic undo.\n确认写入以上内容？无法自动撤销。")) return "Cancelled / 已取消";
const {map, targets} = await preflight();
const done = [];
let stage = "starting / 开始";
try {
    if (plan.category) {
        stage = "creating collection / 新建分类";
        const col = new z.Collection();
        col.libraryID = lib;
        col.parentID = map.get(plan.root).id;
        col.name = plan.category;
        await col.saveTx();
        ensure(col.parentID === map.get(plan.root).id, "Unexpected parent / 上级分类不符");
        map.set("@new", col);
    }
    for (const [i,row] of plan.decisions.entries()) {
        const {paper:p,add} = row;
        const item = targets[i];
        stage = "record / 条目 " + (i+1);
        if (!row.key || add.collections.length || add.tags.length) {
            for (const key of add.collections) item.addToCollection(map.get(key).id);
            for (const tag of add.tags) item.addTag(tag);
            await item.saveTx();
        }
        stage = item.key + " attachment / 附件";
        if (add.pdf) {
            ensure(await sha(p.pdf) === p.sha256, "PDF changed / PDF 已变化");
            const a = await z.Attachments.importFromFile({file:p.pdf,parentItemID:item.id,contentType:"application/pdf"});
            ensure(a.parentID === item.id && (await sha(await a.getFilePathAsync())) === p.sha256,"Copy differs / 副本与原件不一致");
        }
        stage = item.key + " note / 笔记";
        if (add.note) {
            const note = new z.Item("note");
            note.libraryID = lib;
            note.parentID = item.id;
            const surname = p.authors[0].lastName || p.authors[0].name;
            const heading = (plan.language === "en+zh" ? "Scholar Summary · 文献简介" : "Scholar Summary")
                + " | " + surname + " (" + p.year + ") | " + p.short;
            note.setNote('<div data-schema-version="9"><p>' + escapeHTML(heading) + '</p><p>' +
                escapeHTML(p.summary).replace(/\n\n/g,"</p><p>").replace(/\r?\n/g,"<br>") + "</p></div>");
            await note.saveTx();
            ensure(note.parentID === item.id && note.getNoteTitle().startsWith("Scholar Summary"), "Check note / 请检查笔记");
        }
        stage = item.key + " verification / 核验";
        ensure([plan.root,...p.folders].every(k => item.getCollections().includes(map.get(k).id)), "Missing collection / 缺少分类");
        ensure(add.tags.every(t => item.getTags().some(x => fold(x.tag) === fold(t))), "Missing tag / 缺少标签");
        done.push({key:item.key,title:p.title});
    }
    return JSON.stringify({status:"applied",message:"Verify with a fresh snapshot / 请用新快照复核",done});
} catch (e) {
    return JSON.stringify({status:"partial",message:"Stop and inspect. Do not replay. / 可能只写入了部分内容，请先核对，勿重跑。",stage,done,error:String(e)});
}
