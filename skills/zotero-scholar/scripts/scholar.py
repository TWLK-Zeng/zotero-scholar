#!/usr/bin/env python3
"""Preview Zotero changes locally. 在本地预览，不联网、不写入 Zotero。"""
import copy
import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
import library as lib
from planner import plan, profile


def bridge(report, token, category=None):
    lib.require(report["token"] == token, "Stale review token. Plan again. / 预览凭据已失效，请重新预览。")
    lib.require(report["category"] == category, "Review and approve the exact new collection name / 请核对并明确批准新分类全名")
    selected = [d for d in report["decisions"] if d["status"] != "unchanged"]
    lib.require(0 < len(selected) <= 10, "Export 1–10 changed papers per reviewed batch / 每批导出 1 至 10 篇有变更的文献")
    payload = {k: report[k] for k in ("root", "name", "tree", "paths", "category", "language")}
    payload["decisions"] = selected
    # Encode *data* twice. It can neither terminate the string nor become program text.
    source = Path(__file__).with_name("native.js").read_text(encoding="utf-8")
    lib.require(source.count("__SCHOLAR_JSON__") == 1, "Unexpected bridge template / 写入模板异常")
    return source.replace("__SCHOLAR_JSON__", json.dumps(json.dumps(payload, ensure_ascii=True)))


def verify(s, cfg, data):
    data = copy.deepcopy(data)
    # Recompute desired state against the new inventory, including an approved new folder.
    if "proposal" in data:
        name = data.pop("proposal")["name"]
        found = [k for k, v in s["collections"].items()
                 if v["parent"] == cfg["root"] and v["name"] == name]
        lib.require(len(found) == 1, "Check the new collection / 请核对新分类")
        if "tree" in cfg:
            cfg = copy.deepcopy(cfg)
            cfg["tree"][found[0]] = dict(name=name, parent=cfg["root"])
        for p in data["papers"]:
            if p["folders"] == ["@new"]:
                p["folders"] = found
    report = plan(s, cfg, data)
    pending = [d["paper"]["title"] for d in report["decisions"] if d["status"] != "unchanged"]
    lib.require(not pending, "Outstanding changes / 仍有待处理项目: " + repr(pending))
    return dict(status="no pending additions", message="No pending additions / 无待新增内容",
                records=len(report["decisions"]))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, f"Invalid command / 命令参数有误 — {message}\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = Parser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True, title="Commands / 命令")
    ex = sub.add_parser("extract", help="Read PDF pages / 提取 PDF 分页文本")
    ex.add_argument("folder")
    ex.add_argument("files", nargs="+")
    snap = sub.add_parser("snapshot", help="Read a library copy / 读取文献库副本")
    snap.add_argument("database")
    snap.add_argument("output")
    snap.add_argument("--storage", help="Opt in to hashing readable stored attachments / 选择核对可读取的托管附件指纹")
    snap.add_argument("--storage-root", help="Hash PDFs only in this collection subtree / 仅核对此分类树内的 PDF 指纹")
    for name, desc in {
        "roots":"List collection keys / 列出分类键", "audit":"Check a collection / 审查分类",
        "init":"Create a profile / 生成研究配置", "plan":"Preview additions / 预览新增内容",
        "export":"Prepare a reviewed script / 导出已核对的脚本", "verify":"Check a fresh snapshot / 复核新快照"
    }.items():
        cmd = sub.add_parser(name, help=desc, description=desc)
        cmd.add_argument("snapshot")
        if name in ("init", "audit"):
            cmd.add_argument("root")
        if name in ("plan", "export", "verify"):
            cmd.add_argument("profile")
            cmd.add_argument("batch")
        if name in ("init", "plan", "export"):
            cmd.add_argument("output")
        if name == "export":
            cmd.add_argument("--reviewed", required=True, help="Exact token from the private preview / 填写本次预览的完整凭据")
            cmd.add_argument("--backup-confirmed", action="store_true", required=True,
                             help="Acknowledge a current recoverable backup; the tool does not create one / 确认已做好可恢复备份，工具不自动备份")
            cmd.add_argument("--approve-category", help="Exact name, only for a reviewed creation / 仅新建时填写已批准的分类全名")
    args = ap.parse_args()
    c = args.command
    if c == "extract":
        print(lib.encode([lib.extract(p, args.folder) for p in args.files]))
        return
    if c == "snapshot":
        result = lib.inspect_file(args.database, args.storage, args.storage_root)
    else:
        s = lib.read(args.snapshot)
        if c == "roots":
            print(lib.encode(s["collections"]))
            return
        if c == "audit":
            print(lib.encode(lib.audit(s, args.root)))
            return
        if c == "init":
            result = profile(s, args.root)
        else:
            cfg, data = lib.read(args.profile), lib.read(args.batch)
            if c == "verify":
                print(lib.encode(verify(s, cfg, data)))
                return
            result = plan(s, cfg, data)
            if c == "export":
                lib.require(Path(args.output).suffix == ".js", "Use a private .js file / 输出到私有 .js 文件")
                result = bridge(result, args.reviewed, args.approve_category)
            else:
                print(lib.encode({k: result[k] for k in ("token", "counts", "additions", "category")}))
    lib.save(args.output, result)
    print(f"Created / 已生成 {args.output}. Zotero unchanged / 未修改文献库。")


if __name__ == "__main__":
    try:
        main()
    except FileExistsError as e:
        sys.exit(f"Choose a new output filename / 输出文件已存在，请更换名称 — {e.filename}")
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, sqlite3.Error, subprocess.SubprocessError) as e:
        sys.exit("Stopped / 已停止，请核对输入 — " + str(e))
