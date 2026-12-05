# Loom

[繁體中文](README.zh-TW.md) · [Quickstart](docs/en/quickstart.md) · [CI results](https://github.com/Tzu-Huang/Loom-public/actions/workflows/ci.yml)

**Weave project context, working experience and preferences into knowledge an AI agent can use again.**

Loom is a file-based context workspace for people who work with AI across projects.
It keeps shared rules, project summaries and traceable observations in Markdown,
so the next session has a clear place to start. You can read, edit and version
the knowledge yourself, independently of a particular agent.

Inspired by [Exocortex](https://github.com/Hangghost/Exocortex), Loom uses on-demand
agent workflows and Python standard-library helpers. This public repository
contains fictional examples, reusable workflows and an offline demonstration.
Create a separate private workspace before adding your own information.

## Why Loom?

Project goals, decisions and progress often end up scattered across repositories,
issue trackers and conversations. Starting a new AI session can mean explaining
the same background again, including why an earlier decision was made.

Loom gives that background a navigation structure: read the index, open the
relevant summary, then follow its pointers to original evidence. Experiences
worth keeping become observations with sources and scope; reviewed observations
can become lasting project knowledge or working rules.

It is intended for people comfortable maintaining Markdown and Git. Using the
workflows requires an agent that can read local files. Running the offline demo
does not require an agent, account, network connection or model API.

## What you can do

- **Resume a project:** find its goal, current state, next step and source repository.
- **Customize collaboration:** give the agent shared language preferences, background and working principles.
- **Capture experience:** preserve decisions and lessons with evidence, scope and unresolved questions.
- **Refine knowledge:** ask the agent to assess observations and integrate supported conclusions into existing documents.
- **Check and recover writes:** validate data structure and hashes, inspect operation records, and resume or roll back interrupted writes.

These are on-demand workflows. Loom does not install background synchronization,
scheduled reflection, conversation capture, an embedding store or a model client.
Unsaved or inaccessible conversations do not automatically become memory.

## How context and memory work

Context follows a small reading path:

```text
AGENTS.md → CORE.md → shared rules
                   → projects/INDEX.md → PROJECT.md → source repository
```

Memory separates evidence from conclusions:

```mermaid
flowchart TD
    A[Conversation or explicitly selected source] --> B[Agent captures relevant evidence]
    B --> C[Existing source or new event record]
    C --> D[Observations with sources and scope]
    D --> E[Agent checks evidence and conflicts]
    E --> F[Integrate into rules or project documents]
    E --> G[Keep pending or record dismissal]
    F --> H[Read during future tasks]
```

| Layer | Contents | Responsibility |
| --- | --- | --- |
| Sources and events | Existing decisions, work logs or a new event when needed | Preserve the evidence behind a conclusion |
| Observations | Decisions, lessons, preferences and candidate facts | Record provenance, scope, uncertainty and processing history |
| Lasting knowledge | Rules, project documents and reusable workflows | Integrate supported conclusions into an appropriate existing document |

The agent makes semantic decisions. Python checks structure, source availability
and write integrity; it cannot establish that a conclusion is true. A stale
hash stops a write. An operation journal and before/after copies support replay,
resuming and rollback. See the [memory contract](rules/MEMORY.md).

## Local workflows

| Workflow | When to use it | Result |
| --- | --- | --- |
| [work-session](personal-skills/work-session/SKILL.md) | Start, resume or finish work | Retrieve relevant context; save actual progress when finishing |
| [project-update](personal-skills/project-update/SKILL.md) | Update progress or next steps | Maintain the project summary and synchronize its index |
| [memory-capture](personal-skills/memory-capture/SKILL.md) | Keep a decision, lesson or preference | Create or merge a traceable observation |
| [memory-reflect](personal-skills/memory-reflect/SKILL.md) | Review accumulated observations | Check evidence and integrate supported knowledge |

These are repository instructions routed through [CORE.md](CORE.md), not
automatically installed slash commands. You can ask your agent directly:

```text
Read AGENTS.md and complete the startup reading, then resume the demo project.
Summarize its goal, saved progress and next step.

Record this decision with its source and the conditions where it applies.

Review pending observations and integrate only those supported by evidence.

Finish this session: update the project summary and preserve useful decisions.
```

If the agent cannot find a workflow, point it to its `SKILL.md` explicitly.

## Quick start

Use **Python 3.10+** on Windows or Linux. No third-party Python packages are needed.
From this repository's root:

```sh
python -B scripts/check_public.py --allow-git
python -B scripts/demo.py
```

The demo checks the fictional project index, captures an observation, replays the
operation without duplication, rejects a stale hash, resumes an interrupted write
and rolls it back. All six checks report `pass`. Its temporary workspace is
cleaned up afterward. The decision is preauthored; this tests persistence rather
than agent judgment or productivity.

Initialize your own workspace into an absent or empty sibling directory:

```sh
python -B scripts/init_workspace.py --output ../loom-private
cd ../loom-private
python -B scripts/sync_projects.py --check
python -B scripts/memory.py check
```

Only receipt-listed files are copied, without Git history. Then customize your
private files and ask your agent to follow `AGENTS.md`. See the
[complete quickstart](docs/en/quickstart.md) for expected output and recovery guidance.

## Customize your private workspace

| File | What to customize |
| --- | --- |
| [COMMUNICATION.md](rules/COMMUNICATION.md) | Language and communication preferences |
| [SOUL.md](rules/SOUL.md) | Working principles |
| [USER.md](rules/USER.md) | Only background relevant to your work; replace the fictional profile |
| [PROJECTS.md](rules/PROJECTS.md) | Read the project format before adding summaries |
| [CORE.md](CORE.md) | Shared startup instructions and task routing |

Project summaries hold goals, state, next steps, decisions and source pointers.
Implementation and detailed development records stay in each source repository.
After changing summaries, run `python -B scripts/sync_projects.py --write`.
Issue links may be recorded, but this public template does not include a Linear
connector, credentials or automatic issue synchronization.

Keep fixed schema headings and status values in Traditional Chinese; free text
can use your language. After personalization, the public receipt is intentionally
stale. Use project-index and memory checks for everyday private work.

## Directory map

```text
Loom-public/
├── AGENTS.md                 # Agent entry
├── CORE.md                   # Startup reading and workflow routing
├── rules/                    # Communication, profile, project and memory contracts
├── projects/
│   ├── INDEX.md              # Generated navigation table
│   └── demo/PROJECT.md       # Fictional project summary
├── memory/OBSERVATIONS.md    # Observations and processing history
├── personal-skills/          # Four on-demand agent workflows
├── scripts/                  # Standard-library helpers and tests
├── docs/                     # Bilingual quickstarts and maintenance procedure
├── infra-dev/                # Architecture and reference scope
├── openspec/specs/           # Included capability specifications
└── public-receipt.json       # File inventory and SHA-256 hashes
```

Private usage creates event records under `contexts/` and journals and recovery
copies under `memory/operations/` as needed. These can contain private information.

## Design principles and limits

- **Own the knowledge.** Markdown remains readable and editable without a model.
- **Navigate before loading detail.** Summaries point to original sources rather than copying every repository into context.
- **Keep rules and entry points separate.** Shared policy lives in CORE and rules; tools and workflows have focused responsibilities.
- **Preserve evidence and uncertainty.** A project-specific conclusion does not become a universal rule automatically.
- **Describe what is verified.** Tests cover persistence and boundaries, not semantic accuracy or measured efficiency gains.

Hash checks are not a multi-file transaction. Avoid concurrent editors during
writes. Pattern scanning does not guarantee privacy, and receipts are not
signatures. Review content and licensing before publication. The
[CI workflow](.github/workflows/ci.yml) tests Windows/Linux; consult
[actual runs](https://github.com/Tzu-Huang/Loom-public/actions/workflows/ci.yml)
for a particular commit's result.

## Development and sources

Develop the public product in this repository. Personal workspaces are separate
consumers, not upstream sources to synchronize wholesale. Read the
[maintenance procedure](docs/maintenance.md) before editing receipt-listed files.

```sh
python -B -m unittest discover -s scripts/tests
python -B scripts/demo.py
python -B scripts/check_public.py --allow-git
```

Loom's context layout and capture/reflection concepts were informed by
[Exocortex](https://github.com/Hangghost/Exocortex/tree/a8cfc91820692a50a967f5619cf8cc980375007f).
Its scheduled jobs and commands are not installed by Loom. See
[architecture](infra-dev/README.md) and [NOTICE](NOTICE.md) for scope and attribution.
Loom's original code and documentation use the [MIT License](LICENSE).
