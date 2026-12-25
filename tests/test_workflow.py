"""Synthetic data only. The suite does not open a real library."""
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/zotero-scholar/scripts"))
import library as lib
from planner import plan, profile
from scholar import bridge, verify


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.s, self.c, self.b = [lib.read(ROOT / f"examples/cities/{f}.json")
                                  for f in ("snapshot", "profile", "batch")]
        self.r, self.p = self.s["records"][0], self.b["papers"][0]

    def run_plan(self):
        return plan(self.s, self.c, self.b)

    def fresh(self, n=0):
        f = (self.dir / f"sample {n}.pdf").resolve()
        f.write_bytes(b"%PDF-1.5\n" + bytes([n]) + b"\n%%EOF")
        return dict({k:v for k,v in self.p.items() if k != "existingKey"},
                    authors=[{"firstName":"Alex","lastName":["Smith","Jones","Lee"][n]}],
                    title=["Housing choice and public space", "Heat adaptation at home",
                           "Rental displacement after summer storms"][n],
                    pdf=str(f),sha256=lib.digest(f),doi=f"10.9999/mock.{n}")

    def topic(self):
        self.b["papers"] = [dict(self.fresh(i), folders=["@new"]) for i in range(3)]
        self.b["proposal"] = dict(name="Housing and Climate",scope="Residential climate adaptation",
            boundary="Excludes transport decisions",whyNotTags="Independent recurring retrieval need",
            independence="Three unrelated fictional studies",excluded={k:"Different research outcome"
                for k in lib.subtree(self.s,self.c["root"])})

    def test_alias_reuse(self):
        add = self.run_plan()["decisions"][0]["add"]
        self.assertEqual(add["collections"], ["FOLD0001"])
        self.assertEqual(len(add["tags"]),4)
        self.assertTrue(add["note"])
        self.assertFalse(add["pdf"])

    def test_idempotence(self):
        self.r.update(tags=self.run_plan()["decisions"][0]["paper"]["tags"],
                      collections=["ROOT0001","FOLD0001"], note=True)
        result=self.run_plan()
        self.assertEqual(result["counts"], {"unchanged":1})
        self.assertEqual(verify(self.s,self.c,self.b)["records"],1)
        with self.assertRaises(ValueError): bridge(result,result["token"])

    def test_ambiguous(self):
        self.s["records"].append(dict(self.r,key="ITEM0002"))
        with self.assertRaisesRegex(ValueError,"Multiple"): self.run_plan()

    def test_trash(self):
        self.r["deleted"]=True
        with self.assertRaisesRegex(ValueError,"trash"): self.run_plan()

    def test_doi_conflict(self):
        self.p["doi"]="https://doi.org/10.9999/ab"
        self.r["doi"]="10.9999/XY"
        with self.assertRaisesRegex(ValueError,"Conflicting"): self.run_plan()
        self.r["doi"]="10.9999/AB"
        self.assertEqual(self.run_plan()["counts"],{"update":1})

    def test_wrong_root(self):
        self.s["collections"]["FOLD0001"]["parent"]=None
        with self.assertRaises(ValueError): self.run_plan()

    def test_same_doi_different_author_or_year(self):
        self.r["doi"]=self.p["doi"]="10.9999/study"
        for name,value in (("first","Park"),("year","1999")):
            original=self.r[name]
            self.r[name]=value
            with self.assertRaisesRegex(ValueError,"first author or year"): self.run_plan()
            self.r[name]=original

    def test_existing_root_tag(self):
        self.topic()
        self.r["tags"].append("Housing and Climate")
        with self.assertRaisesRegex(ValueError,"existing tag"):self.run_plan()

    def test_preserve_initial_membership(self):
        self.c["maxCollections"]=1
        self.r["collections"].append("FOLD0002")
        with self.assertRaisesRegex(ValueError,"memberships"): self.run_plan()

    def test_alias_collision(self):
        self.p["tags"].append("Walking")
        with self.assertRaisesRegex(ValueError,"alias"): self.run_plan()

    def test_existing_translated_tag(self):
        self.r["tags"]=["步行"]
        self.c["aliases"]["Pedestrian Travel"]="步行"
        add=self.run_plan()["decisions"][0]["add"]
        self.assertNotIn("Walking",add["tags"])
        self.assertEqual(len(add["tags"]),4)

    def test_tag_sources_in_snapshot(self):
        self.r["tags"]=["步行"]
        self.s["records"].extend([
            dict(self.r,key="ITEM0002",title="City canopy",tags=["Shade"],collections=["FOLD0002"]),
            dict(self.r,key="ITEM0003",title="Archive",tags=["Field Survey"],deleted=True),
            dict(self.r,key="ITEM0004",title="Other project",tags=["Urban Design"],collections=[])])
        row=self.run_plan()["decisions"][0]
        self.assertEqual(row["tagReview"],dict(onItem=["步行"],reused=["Shade"],
                          newToRoot=["Thermal Comfort","Field Survey","Urban Design"]))
        self.assertEqual(len(row["add"]["tags"]),4)

    def test_circular_alias(self):
        self.c["aliases"]["Walking"]="步行"
        with self.assertRaisesRegex(ValueError,"Circular"): self.run_plan()

    def test_bilingual_limit_and_legacy(self):
        self.p["summary"]="A"*200+"\n\n"+"林"*200
        self.run_plan()
        self.p["summary"]+="外"
        with self.assertRaises(ValueError):self.run_plan()
        self.p["summary"]="Legacy mode"
        with self.assertRaises(ValueError):self.run_plan()
        self.c["language"]="English"
        self.run_plan()

    def test_chinese_collection_numbers(self):
        self.s["collections"]["FOLD0001"]["name"]="01、交通"
        self.s["collections"]["FOLD0002"]["name"]="02、教育"
        self.c=profile(self.s,"ROOT0001")
        self.topic()
        for n in ("03、其他","０３．其他","03、交通","03、综合","04、洪水","03 水文"):
            self.b["proposal"]["name"]=n
            with self.assertRaises(ValueError):self.run_plan()
        self.b["proposal"]["name"]="03、洪水"
        self.assertEqual(self.run_plan()["category"],"03、洪水")

    def test_chinese_date_and_note(self):
        with sqlite3.connect(":memory:") as c:
            c.executescript((ROOT/"tests/fixture.sql").read_text(encoding="utf8"))
            c.executescript("""INSERT INTO fields VALUES (1,'date');
                INSERT INTO itemDataValues VALUES (2,'２０２５年８月');
                INSERT INTO itemData VALUES (1,1,2);
                UPDATE itemNotes SET title='文獻摘要｜測試';""")
            row=lib.inventory(c,None)["records"][0]
            self.assertEqual(row["year"],"2025")
            self.assertTrue(row["note"])

    def test_weak_chinese_match(self):
        p=self.fresh()
        p.update(title="换乘",authors=[dict(firstName="二",lastName="王")],doi="")
        self.r.update(first="王",title=p["title"],year=str(p["year"]))
        self.b["papers"]=[p]
        with self.assertRaisesRegex(ValueError,"existingKey"):self.run_plan()
        p["existingKey"]=self.r["key"]
        self.run_plan()

    def test_symbols_distinguish_titles(self):
        self.r["title"]="Analysis in C++"
        self.p["title"]="Analysis in C#"
        with self.assertRaises(ValueError):self.run_plan()

    def test_bad_summary(self):
        self.p["summary"]="x"*201
        with self.assertRaises(ValueError): self.run_plan()

    def test_changed_file(self):
        new=self.fresh()
        self.b["papers"]=[new]
        self.assertEqual(self.run_plan()["counts"],{"new":1})
        Path(new["pdf"]).write_bytes(b"%PDF-1.7 Changed")
        with self.assertRaisesRegex(ValueError,"changed"): self.run_plan()

    def test_file_conflict(self):
        new=self.fresh()
        self.r["pdfs"]=[new["sha256"]]
        self.b["papers"]=[new]
        with self.assertRaisesRegex(ValueError,"conflict"): self.run_plan()

    def test_repeated_inputs(self):
        self.b["papers"] *= 2
        with self.assertRaisesRegex(ValueError,"Duplicate"): self.run_plan()

    def test_stale_approval(self):
        report=self.run_plan()
        self.p["summary"]="Updated summary\n\n更新后的简介"
        with self.assertRaisesRegex(ValueError,"Stale"): bridge(self.run_plan(), report["token"])

    def test_strict_creation(self):
        self.topic()
        report=self.run_plan()
        with self.assertRaisesRegex(ValueError,"approve"): bridge(report,report["token"])
        self.assertIn("Housing and Climate",bridge(report,report["token"],report["category"]))
        self.c["policy"]="conservative"
        with self.assertRaisesRegex(ValueError,"disabled"): self.run_plan()

    def test_independence(self):
        self.topic()
        for p in self.b["papers"]:p["authors"][0]["lastName"]="Same"
        with self.assertRaisesRegex(ValueError,"three independent"): self.run_plan()
        self.b["papers"]=self.b["papers"][:1]
        with self.assertRaisesRegex(ValueError,"three independent"): self.run_plan()

    def test_nested_boundary(self):
        self.topic()
        self.s["collections"]["NEST0001"]=dict(name="Housing and Climate",parent="FOLD0002")
        self.c=profile(self.s,"ROOT0001")
        with self.assertRaisesRegex(ValueError,"exclusions"): self.run_plan()
        self.b["proposal"]["excluded"]["NEST0001"]="Should not count as an exclusion"
        with self.assertRaisesRegex(ValueError,"Overlapping"): self.run_plan()

    def test_snapshot_source_untouched(self):
        dbfile=self.dir/"personal.sqlite"
        conn=sqlite3.connect(dbfile)
        try:
            conn.executescript((ROOT/"tests/fixture.sql").read_text(encoding="utf8"))
            conn.commit()
        finally:
            conn.close()
        before=(lib.digest(dbfile),dbfile.stat().st_mtime_ns)
        s=lib.inspect_file(dbfile)
        self.assertEqual(before,(lib.digest(dbfile),dbfile.stat().st_mtime_ns))
        self.assertEqual(len(s["records"]),1)
        self.assertEqual(lib.audit(s,"ROOT0001")["papers"],1)
        self.assertTrue(s["records"][0]["note"])
        self.assertNotIn("hidden words",json.dumps(s))
        self.assertEqual(len(list(self.dir.iterdir())),1)

    def test_no_clobber(self):
        f=self.dir/"out.txt"
        lib.save(f,"a")
        with self.assertRaises(FileExistsError):lib.save(f,"b")
        self.assertEqual(f.read_text(),"a")

    def test_doi_candidates(self):
        first = "x" * 7012 + " (10.9999/(S)T.23). 10.9999/(s)t.23。"
        second = "10.9999/Foo(2) /suppl/doi:10.9999/partial.\n123/-/appendix"
        self.assertEqual(lib.doi_candidates([first,second,"10.9999/third"]),
                         ["10.9999/(S)T.23", "10.9999/Foo(2)"])
        self.assertEqual(lib.doi_candidates(["10.9999/", "next page"]), [])

    def test_hyphen_recovery_requires_both_streams(self):
        normal = ["10.9999/A.123456.77. 10.9999/unrelated"]
        raw = "DOI 10.9999/A.123-\n  456.77. 10.9999/extra-\n99"
        self.assertEqual(lib.doi_candidates(lib.restore_hyphens(normal, raw)),
                         ["10.9999/A.123-456.77", "10.9999/unrelated"])
        self.assertIn("123456", normal[0])

    def test_version_notice_is_a_review_signal(self):
        flags=lib.version_flags(["This manuscript is a preprint. Link to the\npublished version: 10.9999/test"])
        self.assertEqual(len(flags),2)
        self.assertEqual(len(lib.version_flags(["本文为预印本。正式版链接"])),2)
        self.assertEqual(lib.version_flags(["Our dataset includes preprint citations."]),[])

    def test_scoped_pdf_reads(self):
        from unittest.mock import patch
        from contextlib import closing
        for i in range(1,5):
            folder = self.dir / f"FILE000{i}"
            folder.mkdir()
            (folder/"study.pdf").write_bytes(b"%PDF-1.5")
        f=self.dir/"FILE0001"/"study.pdf"
        with closing(sqlite3.connect(":memory:")) as c:
            c.executescript((ROOT/"tests/fixture.sql").read_text(encoding="utf8"))
            c.executescript("""
                INSERT INTO collections VALUES (2,'FOLD0001','Streets',1,1);
                UPDATE collectionItems SET collectionID=2;
                INSERT INTO itemTypes VALUES (7,'attachment');
                INSERT INTO items VALUES (4,'FILE0001',7,1),(5,'ITEM0002',4,1),
                    (6,'FILE0002',7,1),(7,'FILE0003',7,1),(8,'FILE0004',7,1);
                INSERT INTO deletedItems VALUES (8);
                INSERT INTO itemAttachments VALUES (4,1,'storage:study.pdf','application/pdf'),
                    (6,5,'storage:study.pdf','application/pdf'),
                    (7,NULL,'storage:study.pdf','application/pdf'),
                    (8,1,'storage:study.pdf','application/pdf');
            """)
            with patch.object(lib,"digest",wraps=lib.digest) as digest:
                snap=lib.inventory(c,self.dir.resolve(),"ROOT0001")
                digest.assert_called_once_with(f.resolve())
            self.assertEqual(snap["otherHashes"],[])
            self.assertEqual(lib.audit(snap,"ROOT0001")["unverifiedPDF"],[])
            with self.assertRaises(ValueError):lib.inventory(c,None,"ROOT0001")
            with self.assertRaises(ValueError):lib.inventory(c,self.dir,"UNKNOWN")
            f.unlink()
            audit=lib.audit(lib.inventory(c,self.dir,"ROOT0001"),"ROOT0001")
            self.assertEqual(audit["unverifiedPDF"],["ITEM0001"])
            self.assertEqual(audit["missingPDF"],[])

    def test_scoped_plan_wrong_root(self):
        self.s["storageRoot"]="FOLD0001"
        with self.assertRaisesRegex(ValueError,"different root"):self.run_plan()

    def test_changed_tree_after_profile(self):
        self.c=profile(self.s,"ROOT0001")
        self.c["scope"]["FOLD0001"]="Custom research question"
        self.run_plan()
        for field,value in (("name","Street planning"),("parent","FOLD0002")):
            old=self.s["collections"]["FOLD0001"][field]
            self.s["collections"]["FOLD0001"][field]=value
            with self.assertRaisesRegex(ValueError,"tree changed"):self.run_plan()
            self.s["collections"]["FOLD0001"][field]=old

    def test_verify_approved_tree_extension(self):
        self.c=profile(self.s,"ROOT0001")
        self.topic()
        report=self.run_plan()
        self.s["collections"]["FOLD0003"]=dict(parent="ROOT0001",name=report["category"])
        for i,d in enumerate(report["decisions"]):
            p=d["paper"]
            self.s["records"].append(dict(self.r,key=f"KEY{i}",collections=["ROOT0001","FOLD0003"],
                title=p["title"],first=p["authors"][0]["lastName"],doi=p["doi"],tags=p["tags"],
                note=True,pdfs=[p["sha256"]]))
        self.assertEqual(verify(self.s,self.c,self.b)["records"],3)
        self.assertNotIn("FOLD0003",self.c["tree"])
        self.s["collections"]["FOLD0002"]["name"]="Changed"
        with self.assertRaisesRegex(ValueError,"tree changed"):verify(self.s,self.c,self.b)

    def test_legacy_tree_and_moved_root(self):
        del self.c["tree"]
        with self.assertRaisesRegex(ValueError,"init"):self.run_plan()
        self.c=profile(self.s,"ROOT0001")
        self.s["collections"]["ROOT0001"]["parent"]="OTHER001"
        with self.assertRaisesRegex(ValueError,"tree changed"):self.run_plan()

    def test_identical_display_path_different_parent(self):
        folder=self.s["collections"]["FOLD0001"]
        folder["name"]="Mobility / Streets"
        self.c=profile(self.s,"ROOT0001")
        folder.update(parent="FOLD0002",name="Streets")
        with self.assertRaisesRegex(ValueError,"tree changed"):self.run_plan()

    def test_batch_totals_and_replay(self):
        report=self.run_plan()
        self.assertEqual(report["additions"],dict(memberships=1,tags=4,notes=1,pdfs=0))
        add=report["decisions"][0]["add"]
        self.r["tags"].extend(add["tags"])
        self.r["collections"].extend(add["collections"])
        self.r["note"]=True
        self.assertFalse(any(self.run_plan()["additions"].values()))

    def test_audit_includes_nested_doi_pairs_only(self):
        self.r["doi"]="10.9999/PAIR"
        self.s["records"].extend([
            dict(self.r,key="ITEM0002",doi="https://doi.org/10.9999/pair",collections=["FOLD0002"]),
            dict(self.r,key="ITEM0003",deleted=True),
            dict(self.r,key="ITEM0004",collections=[])])
        report=lib.audit(self.s,"ROOT0001")
        self.assertEqual(report["sharedDOIs"],{"10.9999/pair":["ITEM0001","ITEM0002"]})
        self.assertEqual(report["papers"],2)

    def test_cli_preview_and_handoff(self):
        def run(*args):
            return subprocess.run([sys.executable,"-B",str(ROOT/"skills/zotero-scholar/scripts/scholar.py"),*args],
                                  cwd=self.dir,timeout=20,capture_output=True)
        files=[str(ROOT/"examples/cities"/(s+".json")) for s in ("snapshot","profile","batch")]
        self.assertEqual(run("plan",*files,"review.json").returncode,0)
        token=lib.read(self.dir/"review.json")["token"]
        command=["export",*files,"handoff.js","--reviewed",token]
        self.assertNotEqual(run(*command).returncode,0)
        self.assertFalse((self.dir/"handoff.js").exists())
        self.assertEqual(run(*command,"--backup-confirmed").returncode,0)
        self.assertNotIn("__SCHOLAR_JSON__",(self.dir/"handoff.js").read_text(encoding="utf8"))

    @unittest.skipUnless(shutil.which("node"), "Node.js needed for mock desktop")
    def test_native_mock(self):
        for scenario in ("update","cancel","stale","moved","partial","create","topic"):
            with self.subTest(scenario=scenario):
                self.p["summary"]='A <test> "quoted" text. "); throw new Error("injected"); //\n\n测试简介。'
                if scenario=="create":self.b["papers"]=[self.fresh()]
                if scenario=="topic":self.topic()
                report=self.run_plan()
                js=bridge(report,report["token"],report["category"])
                f=self.dir/"handoff.js"
                f.write_text(js,encoding="utf-8")
                subprocess.run(["node",str(ROOT/"tests/desktop.cjs"),str(f),scenario],check=True,timeout=20)


if __name__=="__main__":
    unittest.main()
