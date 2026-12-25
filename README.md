# Zotero Scholar

**English** · [简体中文](README.zh-CN.md)　|　[Setup](docs/guide.md) · [Five examples](examples/README.md) · [Test report](docs/test-report.md)

**File papers in the collections you already use, reuse your tags, and leave a short note for the next time you open a paper.**

Zotero Scholar is a Codex skill for organizing research papers. Attach a PDF and describe your research question. The skill explains where each paper fits, shows exactly what it would add, and flags decisions that need a second look. You can stop at the preview and leave Zotero untouched.

`v0.1.2 preview` · Personal Zotero libraries · Python 3.10+ · English and Chinese · [MIT](LICENSE)

## What does a review look like?

Suppose you study public space. Your library has collections for **Streets** and **Mobility**. A new paper measures shade on walking routes. Is the word *walking* enough to file it under both?

Here is a preview from the [fictional Cities example](examples/cities/batch.json).

> **Measuring shade on walking routes** · Lee, 2025  
> Reuse the existing record · Add 1 collection membership, 4 tags and 1 child note · No PDF copy
>
> **Collections**　Keep `Cities` and add `Cities → Streets`. The authors measured shade. Walking routes defined where they sampled. Leave out `Mobility` because the study never asked why pedestrians chose a route.
>
> **Tags**　Keep `Walking`. The profile maps `Pedestrian Travel` to that tag. Add `Shade`, `Thermal Comfort`, `Field Survey` and `Urban Design`.
>
> **Note**　A one-district survey measured afternoon shade on walking routes. Morning conditions were not observed.
>
> 研究在一个城区调查了步行路线的午后遮阴情况，未观测早晨时段。
>
> **Evidence**　Methods on PDF page 2 and limitations on page 5.

A paper that releases a reusable dataset and presents an independent evaluation method could belong in both collections. A preprint linking to the published article's DOI calls for a version check before filing.

## Get started

### Try the examples first

Download the repository and run this command from its root. All you need is Python. It works offline without Zotero or an AI account.

```sh
python -B examples/demo.py
```

The demo validates five prepared plans spanning urban studies, clinical methods, computing, history and ecology. [Explore the cases and generate a full preview](examples/README.md).

### Review your own papers in Codex

1. **Install the skill.** Unzip the standalone package or copy [`skills/zotero-scholar`](skills/zotero-scholar) from the repository. Place the entire `zotero-scholar` folder in the Codex skills directory. The table shows the defaults. If you set `CODEX_HOME`, use its `skills` subdirectory.
2. **Prepare PDF extraction.** Use Poppler's `pdftotext` or install the Python alternative with `python -m pip install pypdf`. Scanned pages may require visual review or OCR.
3. **Start a new conversation.** Attach one to three papers and adapt the prompt below. PDFs alone are enough for suggestions. To match real items and collections, also provide a trusted local backup path or [private snapshot](skills/zotero-scholar/references/workflow.md).

| System | Expected location after installation |
|---|---|
| Windows | `%USERPROFILE%\.codex\skills\zotero-scholar\SKILL.md` |
| macOS / Linux | `~/.codex/skills/zotero-scholar/SKILL.md` |

```text
Use $zotero-scholar to review these papers for my Cities collection.
I study thermal comfort in public spaces. Flag duplicates and uncertain
versions first. Explain primary and secondary collections, reuse existing
tags, and draft one English–Chinese note per paper. Preserve limitations
and list page references separately. Preview only. Do not create
collections, export a script or change Zotero.
```

Upgrading from v0.1.1? Run `init` with a fresh snapshot and transfer your preferences. The new profile checks collection keys, names and parents so a reorganization invalidates an outdated plan. [Upgrade instructions](docs/guide.md).

## Fit the workflow to your research

| Question | Default behavior |
|---|---|
| Can a paper belong in several collections? | Usually one or two, with a limit of three subcollections for new assignments. Keep existing memberships and use one shared record. |
| What if nothing fits? | Leave a relevant paper at the root. Balanced mode requires three independent studies, two distinct first-author surnames or institutions, a case against each existing subcollection, and approval of the exact new name. Conservative mode blocks creation. |
| How do tags stay consistent? | Suggest 5–7 terms. Separate tags already on the paper, tags reused from the subtree and terms new to that subtree. Store aliases per research area and preserve old tags. |
| Can I use one language? | Yes. The default is one child note with English followed by Chinese, up to 200 characters per language. Choose from [six note formats](skills/zotero-scholar/references/notes.md). Personal notes stay intact. |
| Can I review a backlog? | Audit shared DOIs, root-only papers, missing tags and missing summaries before planning batches. Summary detection uses title prefixes. Check custom note titles manually. |

## When does Zotero change?

**Preview and export leave the library untouched.** The agent reads papers and proposes decisions. The local CLI checks the plan for up to 100 papers at a time. Export requires a review token and confirmation of a backup, with 1–10 changed papers per batch. You make the backup yourself.

Changes begin only when you run the exported JavaScript in Zotero and confirm the additions. **Desktop writing is experimental and tested only with a mock client.** Individual saves can succeed before a later step fails. Try a disposable library first. Stop and inspect the report after any error. [Backup and recovery](docs/guide.md) · [Security](SECURITY.md)

**Data access**　Snapshots include metadata across the personal library, including trashed item identities. They omit note bodies. Use `--storage-root` to limit PDF hashing. The CLI works offline. Your AI host may process uploads remotely. Keep snapshots, extracted text and reports outside the repository. [Privacy](PRIVACY.md)

---

[Filing rules](skills/zotero-scholar/references/decisions.md) · [CLI reference](skills/zotero-scholar/references/workflow.md) · [Architecture](docs/architecture.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Cite this project](CITATION.cff)

This independent project is unaffiliated with Zotero.
