# Loom

[繁體中文](README.zh-TW.md) · [Quickstart](docs/en/quickstart.md)

**Readable project context and recoverable memory writes for file-based AI work.**

Repeatedly explaining a project's state is expensive. Loom gives an agent a
small navigation path through rules, project summaries and original evidence.
Useful observations stay in Markdown, with sources and explicit uncertainty.

This public template uses fictional data and is provided under the [MIT License](LICENSE).
See [CI results](https://github.com/Tzu-Huang/Loom-public/actions/workflows/ci.yml)
and [source and license information](NOTICE.md).

## How it works

```text
rules + project index -> relevant summary -> original evidence
evidence -> agent judgment -> pending observation
observation -> agent judgment -> scoped knowledge
                    Python: hashes, journal, replay, recovery
```

The agent decides what deserves retention. The Python standard-library helpers
validate structure and write integrity. A stale hash stops a write; an operation
journal and before/after copies support resuming or rolling back partial writes.

## Try the demo

With Python 3.10+ in this candidate's root:

```sh
python -B scripts/demo.py
```

It checks the fictional project index, captures one observation, repeats the
operation without duplicating it, rejects a stale hash, simulates an interrupted
write, resumes it, and rolls it back. The workspace is temporary and cleaned up.
All six checks report `pass`; no account, network or model API is needed.

## Start your own workspace

Follow the [quickstart](docs/en/quickstart.md) to verify the candidate and create
a separate private workspace. Keep real profile and project data out of this
public template. A compatible file-reading agent can then follow [CORE](CORE.md)
and the [local skills](personal-skills/README.md).

## Reliability and limits

- Tests exercise replay, conflict detection, partial writes, recovery and export boundaries.
- [CI](.github/workflows/ci.yml) defines Windows/Linux checks; a workflow file is not evidence of a successful remote run.
- This demo replays a preauthored decision; it does not measure agent judgment or productivity gains.
- No background service, automatic conversation capture, embedding store or model client is installed.
- Hash checks are not a multi-file transaction. Avoid concurrent editors; see [memory contract](rules/MEMORY.md).
- Pattern scanning does not guarantee privacy. Content and licensing review remain separate requirements.
- Internal schema headings and status values remain Traditional Chinese. The English quickstart explains them.

## Sources and maintenance

Inspired by Exocortex's file-based context design. Loom's implementation and
on-demand scope are described in [architecture](infra-dev/README.md).
See [NOTICE](NOTICE.md) for provenance and license scope, and
[maintenance](docs/maintenance.md) for candidate updates.
