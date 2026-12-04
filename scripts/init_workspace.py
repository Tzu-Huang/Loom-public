"""Copy a verified fictional public template into a separate private directory."""
import argparse
from pathlib import Path
import sys
from export_public import bundle, write_bundle


def initialize(source, output):
    return write_bundle(source, output, bundle(source))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = initialize(args.source, args.output)
        print("Initialized private workspace: " + str(len(result["files"])) + " files; no Git history copied")
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print("Initialization failed: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
