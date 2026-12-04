# Loom architecture

Loom stores context in Markdown. An agent chooses relevant sources, evaluates
evidence and prepares minimal payloads. Python helpers synchronize the project
index and persist memory operations with hashes, journals and recovery copies.

```text
CORE -> rules -> project index -> project summary -> original evidence
source -> agent capture decision -> helper -> pending observation
pending observation -> agent reflection -> helper -> scoped knowledge file
```

Files remain readable without a model. Semantic selection and promotion require
an agent or a person; deterministic tests do not evaluate their judgment.
The offline demo supplies a preauthored fictional decision to exercise storage.

The reference design is Exocortex at the revision linked in [NOTICE](../NOTICE.md).
Its documents describe periodic Observer/Reflector jobs. Loom uses on-demand
skills and its own local persistence helpers; it installs no upstream scheduler,
hooks, model client or publish command. The manifest-based candidate exporter
is maintained separately from the runtime memory workflow.

See [memory rules](../rules/MEMORY.md), [skills](../personal-skills/README.md),
[helper commands](../scripts/README.md) and [update procedure](../docs/maintenance.md).
