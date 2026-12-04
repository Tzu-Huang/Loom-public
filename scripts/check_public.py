"""Check candidate integrity, known secret patterns and authored Markdown links.

This is a bounded scanner, not a semantic privacy or license approval system.
"""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
from export_public import RECEIPT, bundle, digest, no_links, require

REQUIRED = {"AGENTS.md", "CORE.md", "rules/COMMUNICATION.md", "rules/SOUL.md", "rules/USER.md",
            "rules/PROJECTS.md", "rules/MEMORY.md", "projects/INDEX.md", "projects/demo/PROJECT.md",
            "memory/OBSERVATIONS.md", "README.md", "README.zh-TW.md", "docs/en/quickstart.md",
            "docs/zh-TW/quickstart.md", "NOTICE.md", "LICENSE", "scripts/demo.py"}
PATTERNS = {
    "private-key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE" + r" KEY-----",
    "provider-token": r"\b(?:gh[pousr]_" + r"[A-Za-z0-9]{30,}|sk-" + r"[A-Za-z0-9_-]{24,}|lin_api_" + r"[A-Za-z0-9]{20,})",
    "aws-access-key": r"\bAKIA" + r"[A-Z0-9]{16}\b",
    "credential-assignment": r"(?i)\b(?:api_key|password|secret|access_token)\s*[:=]\s*[\"']?[A-Za-z0-9_+/=-]{16,}",
    "private-path": r"(?i)(?:[a-z]:[/\\](?:Users|Personal_repo)[/\\]|/(?:home|Users)/[\w.-]+/)",
    "private-issue-link": r"https?://" + r"linear\.app/[^\s)]+",
}


def scan(files):
    findings = []
    for name, data in files.items():
        text = data.decode("utf-8")
        for label, pattern in PATTERNS.items():
            if re.search(pattern, text):
                findings.append(name + ": " + label)  # Do not echo a matched secret.
    return findings


def prose(text):
    return re.sub(r"(?ms)^(```|~~~).*?^\1[^\n]*$", "", text)


def anchors(text):
    result, counts = set(), {}
    for title in re.findall(r"(?m)^#{1,6}\s+(.+?)\s*#*$", prose(text)):
        title = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
        number = counts.get(title, 0)
        result.add(title + ("-" + str(number) if number else ""))
        counts[title] = number + 1
    return result


def links(root, files):
    root = no_links(root).resolve()
    findings = []
    for name, data in files.items():
        if not name.endswith(".md"):
            continue
        text = prose(data.decode("utf-8"))
        # Authored docs use inline Markdown links; also validate reference definitions.
        targets = re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", text)
        targets += re.findall(r"(?m)^\s*\[[^\]]+\]:\s*(\S+)", text)
        for raw in targets:
            raw = raw.split(' "', 1)[0].strip().strip("<>")
            url = urlsplit(raw)
            if url.scheme in {"https", "http", "mailto"}:
                continue
            if url.scheme or url.netloc or raw.startswith("/") or "\\" in raw:
                findings.append(name + ": unsafe link")
                continue
            target = (root / name).parent / unquote(url.path) if url.path else root / name
            resolved = target.resolve()
            if not resolved.is_relative_to(root):
                findings.append(name + ": escaped link")
                continue
            rel = resolved.relative_to(root).as_posix()
            if rel not in files:
                findings.append(name + ": missing link " + rel)
            elif url.fragment and rel.endswith(".md") and unquote(url.fragment) not in anchors(files[rel].decode("utf-8")):
                findings.append(name + ": missing anchor " + rel)
    return findings


def check(root, allow_git=False):
    root = no_links(root).resolve()
    files = bundle(root)
    require(REQUIRED <= files.keys(), "Candidate is missing required entry files")
    # Walk without following links. No cache, personal additions or empty mystery folders.
    allowed_dirs = {p.as_posix() for n in [*files, RECEIPT] for p in Path(n).parents if str(p) != "."}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            rel = path.relative_to(root).as_posix()
            if allow_git and rel == ".git":
                continue
            no_links(path)
            if path.is_dir():
                require(rel in allowed_dirs, "Unlisted directory: " + rel)
                pending.append(path)
            else:
                require(rel in files or rel == RECEIPT, "Unlisted file: " + rel)
    findings = scan(files) + links(root, files)
    require(not findings, "Candidate checks failed: " + "; ".join(findings))
    return {"files": len(files), "receipt_sha256": digest((root / RECEIPT).read_bytes()),
            "checks": "pass", "publication": "requires separate content/license review and CI evidence",
            "scan_limit": "Known patterns only; no semantic privacy guarantee or external URL validation"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--allow-git", action="store_true", help="Allow checkout metadata only; never exported")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(check(args.root, args.allow_git), sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print("Check failed: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
