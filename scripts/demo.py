"""Offline fictional walkthrough using public helper APIs in a temporary workspace."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import memory as m
import sync_projects as sync
from init_workspace import initialize

NOW = "2026-01-01T00:00:00+00:00"


def expect(condition, message):
    if not condition:
        raise RuntimeError(message)


def operation(store, number, kind="capture", **fields):
    return dict(operation_id="op-10000000-0000-4000-8000-" + f"{number:012d}",
                type=kind, recorded_at=NOW, reason="Fictional offline demonstration",
                observations_hash=m.digest(m.read(store.observations)), **fields)


def run(source):
    with tempfile.TemporaryDirectory(prefix="loom-demo-") as temp:
        root = (Path(temp) / "workspace").resolve()
        initialize(source, root)
        with redirect_stdout(StringIO()):
            expect(sync.main(["--root", str(root), "--check"]) == 0, "Index mismatch")
        store = m.Store(root)
        payload = operation(store, 1, observations=[{
            "id": "obs-20000000-0000-4000-8000-000000000001", "recorded_at": NOW,
            "kind": "decision", "scope": "project:demo", "evidence": "documented",
            "sources": [{"locator": "projects/demo/PROJECT.md", "anchor": "關鍵決策", "revision": None}],
            "body": {"觀察": "示範專案以離線檔案保存資料。", "意義與適用條件": "僅適用虛構 demo。", "尚待確認": "無真實專案證據。"}}])
        store.prepare(payload)
        store.execute(payload["operation_id"])
        captured = store.observations.read_bytes()
        store.prepare(payload)
        store.execute(payload["operation_id"])
        expect(store.observations.read_bytes() == captured and len(store.parse()) == 1, "Replay duplicated data")
        # Stale hash must reject before creating a new operation ledger.
        conflict = operation(store, 2)
        conflict["observations_hash"] = "0" * 64
        try:
            store.prepare(conflict)
        except m.MemoryError as exc:
            expect(exc.code == 4, "Unexpected conflict code")
        else:
            raise RuntimeError("Stale hash accepted")
        expect(store.observations.read_bytes() == captured, "Conflict changed observations")
        paths = ["projects/demo/context/one.md", "projects/demo/context/two.md"]
        reflected = operation(store, 3, "reflect",
            updates=[{"path": path, "before_hash": None, "content": "# Demo decision\n\nFictional offline files.\n"} for path in paths],
            decisions=[{"id": store.parse()[0]["id"], "status": "integrated", "reason": "Fictional project decision",
                        "destinations": [{"path": path, "anchor": "# Demo decision"} for path in paths]}])
        store.prepare(reflected)
        original = m.atomic

        def interrupted(path, data):
            if path == root / paths[1]:
                raise OSError("Intentional demo interruption")
            return original(path, data)

        with patch.object(m, "atomic", side_effect=interrupted):
            try:
                store.execute(reflected["operation_id"])
            except m.MemoryError as exc:
                expect(exc.code == 5, "Unexpected interruption code")
            else:
                raise RuntimeError("Interruption did not happen")
        expect((root / paths[0]).exists() and not (root / paths[1]).exists(), "No partial failure")
        expect(store.parse()[0]["status"] == "pending", "Premature promotion")
        first_time = (root / paths[0]).stat().st_mtime_ns
        store.execute(reflected["operation_id"])
        expect(store.parse()[0]["status"] == "integrated", "Resume failed")
        expect((root / paths[0]).stat().st_mtime_ns == first_time, "Resume rewrote completed file")
        store.execute(reflected["operation_id"], rollback=True)
        expect(store.observations.read_bytes() == captured, "Rollback failed")
        expect(all(not (root / path).exists() for path in paths), "Rollback left new files")
        return {"index": "pass", "capture": "pass", "replay": "pass", "conflict": "pass",
                "resume": "pass", "rollback": "pass", "observations": 1,
                "semantic_judgment": "preauthored fictional decision; not evaluated"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps(run(args.source), sort_keys=True))


if __name__ == "__main__":
    main()
