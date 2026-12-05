# Public repository maintenance

The public repository is the source of truth for the public product. Develop
helpers, workflows, documentation and fictional examples here. Personal workspaces
are separate consumers and keep their own profile, projects, observations and history.
There is no automatic synchronization between a personal workspace and this repository.

## Development and publication

1. Work on a branch in this repository. Review every changed file for correctness,
   personal data, sources and licensing. Keep examples fictional.
2. Review the file inventory in `public-receipt.json`. For existing files, update
   only the hashes of reviewed changes. Explicitly review additions and removals;
   never recursively include everything in a working directory.
3. Run the checker, unit tests, demo and the affected quickstart instructions.
   The checker accepts root Git metadata with `--allow-git`.
4. Review the diff, including receipt changes, and commit the tested content.
   Push to this repository only within the authorized publication scope.
5. Check actual Windows/Linux CI runs for that commit. A workflow definition or
   skipped required check is not evidence of success.

For an existing-file documentation change, set `reviewed` to the exact files you
have inspected, then run this Python snippet from the repository root. Do not
use it to conceal an unexplained receipt mismatch:

```python
from pathlib import Path
from hashlib import sha256
import json

root = Path.cwd()
receipt_path = root / "public-receipt.json"
receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
reviewed = ["README.md", "README.zh-TW.md"]
for name in reviewed:
    if name not in receipt["files"]:
        raise ValueError("Review inventory addition separately: " + name)
    receipt["files"][name] = sha256((root / name).read_bytes()).hexdigest()
receipt_path.write_text(
    json.dumps(receipt, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
    encoding="utf-8", newline="\n",
)
```

```sh
python -B scripts/check_public.py --allow-git
python -B -m unittest discover -s scripts/tests
python -B scripts/demo.py
```

## Relationship to the original export

The first public version was produced from an explicitly reviewed manifest and
public overlays in a separate source workspace. Those historical exports are
not the ongoing upstream for this repository. Do not regenerate over newer public
work or import private Git refs. Any future shared fix must be reviewed and
ported explicitly; private data is never copied wholesale in either direction.

`export_public.py` remains available for explicit manifest-based exports. The
public repository does not ship the original private manifest. Its routine
development does not require access to that source workspace.

To use Loom personally, initialize a separate private workspace as described in
the [quickstart](en/quickstart.md). Initialization copies receipt-listed content
without Git history. Later public updates do not automatically overwrite private
customizations; review and apply any relevant changes deliberately.

## Integrity and review limits

The receipt is a reproducibility check, not a signature or a privacy review.
Keep files UTF-8 with LF endings. Export and initialization validate paths and
use exclusive writes, but do not coordinate with hostile concurrent filesystem
writers. Keep inputs and outputs stable while running them. After failure,
inspect retained output and retry into a fresh directory; the tools do not
recursively remove user directories.

The checker validates authored Markdown file links and ordinary heading
fragments, not external URLs, arbitrary HTML or all Markdown syntax. Its secret
patterns are bounded; content review remains necessary. See [NOTICE](../NOTICE.md)
for provenance and licensing.
