"""Export reviewed UTF-8 files only; no Git history or directory copying."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

RECEIPT = "public-receipt.json"
PARTIAL_RECEIPT = ".public-receipt.partial"
BLOCKED = {".git", ".env", ".worktrees", "operations", "contexts", "linear.yml",
           "jira.yml", "devlog.md", "__pycache__", PARTIAL_RECEIPT}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def relative(value):
    require(isinstance(value, str) and value, "Expected relative path")
    parts = value.split("/")
    require(all(p not in ("", ".", "..") and not p.endswith((" ", ".")) for p in parts),
            "Noncanonical path")
    require(not re.search(r'[\\:*?"<>|\x00-\x1f]', value), "Unsafe path characters")
    for part in parts:
        require(not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?:\..*)?", part),
                "Reserved Windows path")
    return PurePosixPath(value)


def public_path(value):
    path = relative(value)
    require(not any(p.casefold() in BLOCKED or p.casefold().startswith(".env.")
                    for p in path.parts), "Forbidden public path")
    require(not value.casefold().startswith("openspec/changes/"), "Private change history")
    require(path.suffix.casefold() not in {".pem", ".key", ".pyc"}, "Forbidden file type")
    return path


def no_links(path):
    """Reject every existing symlink/reparse component, including dangling links."""
    path = Path(os.path.abspath(path))
    for component in [*reversed(path.parents), path]:
        try:
            info = component.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode) and
                not getattr(info, "st_file_attributes", 0) & 0x400,
                "Symlink or reparse point is not allowed")
    return path


def normalized(data):
    return data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_pairs)


def validate_names(names):
    seen = set()
    spellings = {}
    for name in names:
        public_path(name)
        for path in [PurePosixPath(name), *PurePosixPath(name).parents]:
            text = str(path)
            require(spellings.setdefault(text.casefold(), text) == text,
                    "Inconsistent path component casing")
        key = name.casefold()
        require(key not in seen, "Duplicate destination (case insensitive)")
        seen.add(key)
    for name in seen:
        require(not any(str(p) in seen for p in PurePosixPath(name).parents if str(p) != "."),
                "File/directory destination collision")


def snapshot(root, manifest):
    root = no_links(root).resolve()
    manifest_path = no_links(root / relative(manifest))
    config = read_json(manifest_path)
    require(isinstance(config, dict) and set(config) == {"version", "files"} and config["version"] == 1,
            "Unsupported manifest")
    require(isinstance(config["files"], list) and config["files"], "Empty manifest")
    entries = config["files"]
    for entry in entries:
        require(isinstance(entry, dict) and set(entry) == {"source", "destination", "purpose"},
                "Invalid manifest entry")
        require(isinstance(entry["purpose"], str) and entry["purpose"].strip(), "Missing purpose")
    validate_names([e["destination"] for e in entries] + [RECEIPT])
    files = {}
    for entry in entries:
        source = str(relative(entry["source"]))
        # Private rules and all personal data must be replaced by reviewed overlay files.
        require(source.startswith(("scripts/", "personal-skills/", "openspec/specs/", "public-edition/overlay/")),
                "Forbidden source category")
        public_path(source)
        path = no_links(root / source)
        require(path.is_file() and path.resolve().is_relative_to(root), "Missing or escaped source")
        require(path.stat().st_nlink == 1, "Hard-linked sources are not allowed")
        files[entry["destination"]] = normalized(path.read_bytes())
    return files


def destination(root, output):
    root = no_links(root).resolve()
    output = no_links(output).resolve()
    require(not output.is_relative_to(root) and not root.is_relative_to(output), "Overlapping destination")
    require(not output.exists() or (output.is_dir() and not any(output.iterdir())),
            "Destination must be absent or empty")
    return output


def write_bundle(root, output, files):
    validate_names(list(files) + [RECEIPT])
    output = destination(root, output)
    receipt = {"version": 1, "files": {name: digest(data) for name, data in sorted(files.items())}}
    # Read/validate everything before creating output. Exclusive writes never overwrite.
    # An I/O failure retains an incomplete directory WITHOUT a success receipt.
    output.mkdir(parents=True, exist_ok=True)
    for name, data in sorted(files.items()):
        path = no_links(output / name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    with (output / PARTIAL_RECEIPT).open("xb") as stream:
        stream.write(json_bytes(receipt))
        stream.flush()
        os.fsync(stream.fileno())
    # Publish the receipt only after its complete bytes are on disk.
    require(not (output / RECEIPT).exists(), "Receipt destination appeared during export")
    (output / PARTIAL_RECEIPT).rename(output / RECEIPT)
    return receipt


def export(root, output, manifest="public-edition/manifest.json"):
    return write_bundle(root, output, snapshot(root, manifest))


def bundle(root):
    """Verify receipt-listed bytes; ignore unlisted files here, never copy them."""
    root = no_links(root).resolve()
    receipt = read_json(no_links(root / RECEIPT))
    require(isinstance(receipt, dict) and set(receipt) == {"version", "files"} and receipt["version"] == 1,
            "Unsupported receipt")
    require(isinstance(receipt["files"], dict) and receipt["files"], "Empty receipt")
    validate_names(list(receipt["files"]) + [RECEIPT])
    files = {}
    for name, expected in receipt["files"].items():
        require(isinstance(expected, str) and re.fullmatch(r"[a-f0-9]{64}", expected), "Invalid hash")
        path = no_links(root / name)
        require(path.is_file() and path.stat().st_nlink == 1, "Missing or hard-linked candidate file")
        data = path.read_bytes()
        require(digest(data) == expected, "Receipt mismatch: " + name)
        files[name] = data
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--manifest", default="public-edition/manifest.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        receipt = export(args.root, args.output, args.manifest)
        print(json.dumps({"files": len(receipt["files"]), "receipt_sha256": digest(json_bytes(receipt))}))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print("Export failed: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
