"""Run with python -B examples/demo.py. All data is synthetic."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills/zotero-scholar/scripts"))
from library import read
from planner import plan, profile

def cases():
    sys.stdout.reconfigure(encoding="utf-8")
    snapshot, cfg, batch = (read(HERE / "cities" / f"{x}.json") for x in ("snapshot","profile","batch"))
    a = plan(snapshot, cfg, batch)["decisions"][0]["add"]
    assert len(a["tags"]) == 4 and a["collections"] == ["FOLD0001"] and a["note"] and not a["pdf"]
    print("Cities | reuse existing item, four new tags, Streets / 城市研究：复用条目，新增四个标签并加入街道分类")
    for n, case in enumerate(read(HERE/"fields.json")):
        root = "ROOT0001"
        s = read(HERE/"cities/snapshot.json")
        s["collections"][root]["name"] = case["field"]
        for i,name in enumerate(case["folders"],1):
            s["collections"][f"FOLD000{i}"]["name"] = name
        s["records"][0].update(title=case["title"],tags=[])
        p = dict(batch["papers"][0],title=case["title"],short=case["field"],summary=case["summary"],
                 tags=case["tags"],folders=case["assigned"],reason=case["reason"])
        output = plan(s,profile(s,root),dict(papers=[p]))["decisions"][0]["add"]
        assert output["collections"] == case["assigned"] and output["tags"] == case["tags"]
        print(case["field"],"|",case["reason"])

if __name__ == "__main__":
    cases()
