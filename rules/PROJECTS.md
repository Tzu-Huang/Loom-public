# Project document contract

The index navigates to summaries; implementation and original evidence stay in
each project's source repository. Read its own agent instructions before use.

Each `projects/<name>/PROJECT.md` begins with single-line scalar frontmatter:

| Field | Meaning |
| --- | --- |
| l0 | Short purpose, at most 15 characters |
| description | One-sentence project purpose |
| source_root | Explicit source directory, or literal `null` if unknown |
| status | One of `規劃中`, `進行中`, `暫停`, `已結束`, `待確認` |
| last_updated | Date of substantive summary update, YYYY-MM-DD |

The status values mean planned, active, paused, ended, and unconfirmed.
Keep exactly these six level-two headings in order, even in English documents:

1. `目標`: goal
2. `現況`: current state and limitations
3. `下一步`: next action
4. `關鍵決策`: confirmed decisions and reasons
5. `來源與工作入口`: source material and work entry
6. `Linear 票紀錄`: issue records; use `none` when not used

Linear is optional; no account or integration is required. If used, preserve
the actual issue identifier, link and dated evidence. Do not infer issue state
from local files, post messages or create tickets without authorization.

Update summaries from accessible evidence; do not refresh dates merely because
you read a file. `source_root: null` does not authorize creating a repository.
After a substantive update run the index helper with `--write`, then `--check`.
It owns only the four-column table in INDEX.md. Do not edit those rows manually.
The index's `last_reviewed` changes only when the generated table changes.

See [the example](../projects/demo/PROJECT.md), [helper](../scripts/sync_projects.py)
and [update workflow](../personal-skills/project-update/SKILL.md).
