# Quickstart

[繁體中文](../zh-TW/quickstart.md) · [Home](../../README.md)

## Prerequisites

Use Python 3.10 or later on Windows or Linux. No pip packages, Git, account,
network access or model API are needed for the local walkthrough. Commands below
work in PowerShell and POSIX shells. Use `python3` if that is your Python command.
Run from the candidate root. `-B` prevents unlisted bytecode cache files.

The candidate includes a content receipt. It detects changes but is not a signed
authenticity guarantee. See [publication status](../../NOTICE.md).

## Verify and demonstrate

```sh
python -B scripts/check_public.py --allow-git
python -B -m unittest discover -s scripts/tests
python -B scripts/demo.py
```

The checker reports `checks: pass` plus a receipt hash. The tests must report
`OK`; do not treat failed or skipped required checks as passing. The command includes `--allow-git` to permit root Git metadata in a clone;
it also works in a distribution without Git metadata. Keep the exported line endings (the included .gitattributes uses LF).

The demo emits this stable summary, with JSON key order immaterial:

```json
{"capture": "pass", "conflict": "pass", "index": "pass", "observations": 1, "replay": "pass", "resume": "pass", "rollback": "pass", "semantic_judgment": "preauthored fictional decision; not evaluated"}
```

All writes occur in a temporary workspace. The demo uses the same helper APIs
as the CLI: index check, prepare/apply, repeat the same operation, reject a stale
hash, interrupt the second destination write, resume without rewriting the first,
then roll back to the captured observation. It removes only its own temporary
workspace. The project decision is fictional and preauthored, not model output.

## Initialize a private workspace

The sibling directory below must be absent or empty, outside the candidate.

```sh
python -B scripts/init_workspace.py --output ../loom-private
cd ../loom-private
python -B scripts/sync_projects.py --check
python -B scripts/memory.py check
```

Initialization verifies and copies receipt-listed files only; no Git history or
unlisted files are copied. It refuses an existing nonempty destination, overlapping
paths and symlink/reparse paths. Index check prints `OK: index is synchronized`;
memory check reports zero observations. A write failure leaves an incomplete
directory without a success receipt; inspect it and retry into a different fresh
directory. The tool never recursively deletes a user directory.

Personalize `rules/USER.md` and project summaries only here. Replace the fictional
demo with your own projects; use a real source path or `null` when unknown.
Do not publish this private workspace. After personalization its public receipt
is intentionally stale; use the index and memory checks for daily work rather
than claiming it is still the original public candidate.

## Work with an agent

Ask a file-reading agent to read `AGENTS.md` and `CORE.md`, then start work on a
named project. Ask it to record a decision or reflect on observations when useful.
The [local skills](../../personal-skills/README.md) describe those operations;
they are not automatically installed global commands. Actual agent use depends
on your chosen tool; the offline walkthrough above does not.

## Keep the data format

Keep the six Chinese headings and fixed status values in [project rules](../../rules/PROJECTS.md).
Their meanings are explained there. Free text can be English. Memory bodies use
`觀察` (observation), `意義與適用條件` (meaning and applicability), and `尚待確認`
(uncertainty). Do not translate these keys. See [memory contract](../../rules/MEMORY.md)
for payloads, exit codes, hashes, locking and CLI recovery commands.

On a real hash conflict, read the latest content and merge again; do not replace
the expected hash simply to force an old payload through. Operation copies may
contain personal data and must stay private. The helper does not detect semantic
mistakes or automatically remove secrets.
