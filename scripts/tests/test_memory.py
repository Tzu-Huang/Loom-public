import copy
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import memory as m
import sync_projects as sync

NOW = "2026-11-30T10:00:00-06:00"


def ident(prefix):
    return prefix + str(uuid4())


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.store = m.Store(self.root)
        self.source = self.root / "source.md"
        self.source.write_text("合成來源，非真實個人事實。\n", encoding="utf-8")

    def obs(self, text="重試前核對輸出", **kw):
        result = {
            "id": ident("obs-"), "recorded_at": NOW, "kind": "lesson",
            "scope": "global", "evidence": "documented",
            "sources": [{"locator": str(self.source), "anchor": None, "revision": None}],
            "body": {"觀察": text, "意義與適用條件": "合成跨專案檔案操作", "尚待確認": "獨立證據待查核"}}
        result.update(kw)
        return result

    def payload(self, kind="capture", **kw):
        result = {"operation_id": ident("op-"), "type": kind, "recorded_at": NOW,
                  "reason": "合成驗證", "observations_hash": m.digest(m.read(self.store.observations))}
        result.update(kw)
        return result

    def capture(self, *observations):
        p = self.payload(observations=list(observations or [self.obs()]))
        self.store.prepare(p)
        return self.store.execute(p["operation_id"])

    def reflect(self, status="integrated", paths=("rules/lesson.md",)):
        record = self.store.parse()[0]
        updates, destinations = [], []
        for path in paths if status == "integrated" else ():
            p = self.root / path
            updates.append({"path": path, "before_hash": m.digest(m.read(p)),
                            "content": "# 合成流程\n\n先驗證輸出再重試。\n"})
            destinations.append({"path": path, "anchor": "# 合成流程"})
        return self.payload("reflect", updates=updates, decisions=[{
            "id": record["id"], "status": status, "reason": "合成資料判斷",
            "destinations": destinations}])

    def test_roundtrip_and_replay(self):
        o = self.obs()
        payload = self.payload(observations=[o])
        first = self.store.prepare(payload)
        self.assertEqual(first["counts"]["added"], 1)
        self.store.execute(payload["operation_id"])
        before = self.store.observations.read_bytes()
        self.assertEqual(self.store.prepare(payload)["status"], "applied")
        self.store.execute(payload["operation_id"])
        self.assertEqual(before, self.store.observations.read_bytes())
        self.assertEqual(self.store.parse()[0]["body"], o["body"])
        altered = copy.deepcopy(payload)
        altered["reason"] = "不同操作"
        with self.assertRaises(m.MemoryError):
            self.store.prepare(altered)

    def test_duplicate_and_same_source_different_observations(self):
        self.capture(self.obs())
        duplicate = self.capture(self.obs())
        self.assertEqual(duplicate["counts"]["skipped"], 1)
        self.assertEqual(duplicate["files"], [])
        self.assertEqual(self.capture(self.obs("另一項決策"))["counts"]["added"], 1)
        self.assertEqual(len(self.store.parse()), 2)

    def test_merge_sources_and_preserve_history(self):
        self.capture()
        p = self.reflect()
        self.store.prepare(p)
        self.store.execute(p["operation_id"])
        source2 = self.root / "source2.md"
        source2.write_text("獨立事件", encoding="utf-8")
        merge = {"id": self.store.parse()[0]["id"], "reason": "新獨立來源",
                 "sources": [{"locator": str(source2), "anchor": None, "revision": "v2"}]}
        p = self.payload(merges=[merge])
        self.store.prepare(p)
        self.store.execute(p["operation_id"])
        record = self.store.parse()[0]
        self.assertEqual((len(record["sources"]), record["status"], len(record["processing_history"])),
                         (2, "pending", 2))
        p = self.payload(merges=[merge])
        self.assertEqual(self.store.prepare(p)["counts"]["skipped"], 1)

    def test_bad_input_leaves_observations_and_no_ledger(self):
        self.capture()
        before = self.store.observations.read_bytes()
        variants = [
            {"sources": []}, {"sources": [{"locator": "absent.md", "anchor": None, "revision": None}]},
            {"status": "unknown"}, {"recorded_at": "2026-11-30T10:00:00"},
            {"id": "obs-invalid"}, {"kind": "invalid"}, {"scope": "everything"},
            {"body": {"觀察": "缺少欄位"}}]
        for variant in variants:
            with self.subTest(variant=variant):
                p = self.payload(observations=[self.obs(**variant)])
                with self.assertRaises(m.MemoryError):
                    self.store.prepare(p)
                self.assertFalse(self.store.ledger_path(p["operation_id"]).exists())
                self.assertEqual(before, self.store.observations.read_bytes())
        o = self.obs()
        for observations in ([o, o], [dict(self.obs(), id=self.store.parse()[0]["id"])]):
            with self.assertRaises(m.MemoryError):
                self.store.prepare(self.payload(observations=observations))

    def test_parser_rejects_corrupt_metadata_or_trailing_content(self):
        self.capture()
        data = self.store.observations.read_bytes()
        for corrupt in (data.replace(b'"pending"', b'"unknown"'),
                        data.replace(b'"source_key"', b'"wrong_key"'),
                        data + b"\n## broken\n",
                        data + data[data.index(b"\n## obs-"):]):
            with self.assertRaises((m.MemoryError, ValueError, KeyError)):
                self.store.parse(corrupt)

    def test_event_source_written_before_observation(self):
        event = {"id": ident("evt-"), "recorded_at": NOW, "kind": "work_log",
                 "scope": "loom", "source_label": "目前 session 的 AI 摘要，非逐字稿",
                 "topic": "retry", "content": "## 情境\n合成測試\n\n## 來源\n使用者說法與工具結果"}
        path, _ = self.store.event(event)
        o = self.obs(sources=[{"locator": str(path), "anchor": "情境", "revision": None}])
        p = self.payload(events=[event], observations=[o])
        ledger = self.store.prepare(p)
        self.assertFalse(path.exists())
        self.assertEqual(ledger["files"][-1]["path"], str(self.store.observations))
        self.store.execute(p["operation_id"])
        self.assertTrue(path.exists())
        self.assertEqual(len(self.store.parse()), 1)

    def test_prepare_hash_conflict_and_lock(self):
        self.capture()
        p = self.payload(observations=[self.obs("其他內容")])
        p["observations_hash"] = "stale"
        with self.assertRaises(m.MemoryError) as err:
            self.store.prepare(p)
        self.assertEqual(err.exception.code, 4)
        with self.store.lock():
            with self.assertRaises(m.MemoryError) as err:
                self.store.prepare(self.payload())
            self.assertEqual(err.exception.code, 3)

    def test_apply_conflict_preserves_manual_edit_and_pending(self):
        self.capture()
        p = self.reflect()
        self.store.prepare(p)
        destination = self.root / "rules/lesson.md"
        destination.parent.mkdir()
        destination.write_text("人工新內容", encoding="utf-8")
        with self.assertRaises(m.MemoryError) as err:
            self.store.execute(p["operation_id"])
        self.assertEqual(err.exception.code, 4)
        self.assertEqual(destination.read_text(encoding="utf-8"), "人工新內容")
        self.assertEqual(self.store.parse()[0]["status"], "pending")
        self.assertEqual(self.store.load(p["operation_id"])["status"], "failed")

    def fail_second(self, abrupt=False):
        self.capture()
        p = self.reflect(paths=("rules/one.md", "rules/two.md"))
        self.store.prepare(p)
        original = m.atomic
        def fail(path, data):
            if path == self.root / "rules/two.md":
                if abrupt:
                    raise KeyboardInterrupt()
                raise OSError("合成第二個目的地失敗")
            original(path, data)
        with patch.object(m, "atomic", side_effect=fail):
            with self.assertRaises(KeyboardInterrupt if abrupt else m.MemoryError):
                self.store.execute(p["operation_id"])
        self.assertTrue((self.root / "rules/one.md").exists())
        self.assertEqual(self.store.parse()[0]["status"], "pending")
        return p

    def test_partial_failure_and_resume(self):
        p = self.fail_second()
        ledger = self.store.load(p["operation_id"])
        self.assertEqual(ledger["status"], "failed")
        self.assertEqual(ledger["files"][0]["status"], "applied")
        first = (self.root / "rules/one.md").stat().st_mtime_ns
        self.store.execute(p["operation_id"])
        self.assertEqual(first, (self.root / "rules/one.md").stat().st_mtime_ns)
        self.assertEqual(self.store.parse()[0]["status"], "integrated")

    def test_abrupt_interruption_resume(self):
        p = self.fail_second(abrupt=True)
        self.assertEqual(self.store.load(p["operation_id"])["status"], "applying")
        self.store.execute(p["operation_id"])
        self.assertEqual(self.store.parse()[0]["status"], "integrated")

    def test_write_before_journal_interruption(self):
        self.capture()
        p = self.reflect()
        self.store.prepare(p)
        original = m.atomic
        def interrupted(path, data):
            original(path, data)
            if path == self.root / "rules/lesson.md":
                raise KeyboardInterrupt()
        with patch.object(m, "atomic", side_effect=interrupted):
            with self.assertRaises(KeyboardInterrupt):
                self.store.execute(p["operation_id"])
        self.assertEqual(self.store.load(p["operation_id"])["files"][0]["status"], "prepared")
        self.store.execute(p["operation_id"])
        self.assertEqual(self.store.parse()[0]["status"], "integrated")

    def test_rollback_new_and_existing_files(self):
        self.capture()
        existing = self.root / "rules/one.md"
        existing.parent.mkdir()
        existing.write_bytes(b"original\r\n")
        before = self.store.observations.read_bytes()
        p = self.reflect(paths=("rules/one.md", "rules/two.md"))
        self.store.prepare(p)
        self.store.execute(p["operation_id"])
        self.store.execute(p["operation_id"], rollback=True)
        self.assertEqual(existing.read_bytes(), b"original\r\n")
        self.assertFalse((self.root / "rules/two.md").exists())
        self.assertEqual(before, self.store.observations.read_bytes())
        with self.assertRaises(m.MemoryError):
            self.store.execute(p["operation_id"])

    def test_rollback_protects_later_manual_edits(self):
        p = self.fail_second()
        one = self.root / "rules/one.md"
        one.write_text("後續人工修改", encoding="utf-8")
        with self.assertRaises(m.MemoryError):
            self.store.execute(p["operation_id"], rollback=True)
        self.assertEqual(one.read_text(encoding="utf-8"), "後續人工修改")
        self.assertEqual(self.store.parse()[0]["status"], "pending")

    def test_pending_dismissed_noop_and_inference(self):
        p = self.payload("reflect")
        self.store.prepare(p)
        result = self.store.execute(p["operation_id"])
        self.assertFalse(self.store.observations.exists())
        self.assertEqual(result["files"], [])
        self.capture(self.obs(evidence="inferred"))
        with self.assertRaises(m.MemoryError):
            self.store.prepare(self.reflect())
        for status in ("pending", "dismissed"):
            p = self.reflect(status=status)
            self.store.prepare(p)
            self.store.execute(p["operation_id"])
        record = self.store.parse()[0]
        self.assertEqual(record["status"], "dismissed")
        self.assertEqual(len(record["processing_history"]), 2)
        self.assertFalse((self.root / "rules").exists())

    def test_scope_and_destination_restrictions(self):
        self.capture(self.obs(kind="decision", scope="project:alpha"))
        for path in ("rules/global.md", "scripts/code.py", "../escape.md",
                     "memory/OBSERVATIONS.md", "contexts/work_logs/rewrite.md"):
            with self.subTest(path=path), self.assertRaises(m.MemoryError):
                self.store.prepare(self.reflect(paths=(path,)))
        p = self.reflect(paths=("projects/alpha/context/decision.md",))
        self.store.prepare(p)
        self.store.execute(p["operation_id"])
        self.assertTrue((self.root / "projects/alpha/context/decision.md").exists())

    def test_external_requires_exact_allowlist_on_recovery(self):
        with tempfile.TemporaryDirectory() as outside:
            dest = Path(outside) / "decision.md"
            self.capture(self.obs(kind="decision", scope="project:alpha"))
            p = self.reflect(paths=(str(dest),))
            with self.assertRaises(m.MemoryError):
                self.store.prepare(p)
            allowed = m.Store(self.root, [dest])
            allowed.prepare(p)
            with self.assertRaises(m.MemoryError):
                self.store.execute(p["operation_id"])
            allowed.execute(p["operation_id"])
            self.assertTrue(dest.exists())

    def test_corrupt_backup_rejected(self):
        self.capture()
        p = self.reflect()
        ledger = self.store.prepare(p)
        Path(ledger["files"][0]["after_copy"]).write_text("damaged", encoding="utf-8")
        with self.assertRaises(m.MemoryError):
            self.store.execute(p["operation_id"])
        self.assertEqual(self.store.parse()[0]["status"], "pending")


    def test_destination_changed_after_write_does_not_integrate(self):
        self.capture()
        p = self.reflect(paths=("rules/one.md", "rules/two.md"))
        self.store.prepare(p)
        original = m.atomic
        def concurrent(path, data):
            original(path, data)
            if path == self.root / "rules/two.md":
                (self.root / "rules/one.md").write_text("外部編輯", encoding="utf-8")
        with patch.object(m, "atomic", side_effect=concurrent):
            with self.assertRaises(m.MemoryError):
                self.store.execute(p["operation_id"])
        self.assertEqual(self.store.parse()[0]["status"], "pending")
        self.assertEqual((self.root / "rules/one.md").read_text(encoding="utf-8"), "外部編輯")

    def test_cli_from_other_cwd(self):
        script = Path(m.__file__).resolve()
        result = subprocess.run([sys.executable, str(script), "--root", str(self.root), "check"],
                                cwd=self.root.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["observations"], 0)

    def test_project_update_success_and_memory_failure_preserves_index(self):
        project = self.root / "projects/alpha/PROJECT.md"
        project.parent.mkdir(parents=True)
        project.write_text("---\nl0: 合成專案\ndescription: 隔離測試\nsource_root: null\n"
                           "status: 暫停\nlast_updated: 2026-11-30\n---\n\n# Alpha\n\n"
                           + "\n\n".join("## " + h + "\n\n合成內容" for h in sync.HEADINGS),
                           encoding="utf-8")
        index = self.root / "projects/INDEX.md"
        index.write_text("---\nl0: 合成索引\nlast_reviewed: 2026-11-30\n---\n\n# Index\n\n"
                         + sync.HEADER + "\n| --- | --- | --- | --- |\n",
                         encoding="utf-8")
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(sync.main(["--root", str(self.root), "--write"]), 0)
            self.assertEqual(sync.main(["--root", str(self.root), "--check"]), 0)
        snapshot = index.read_bytes()
        # Pure status branch: no capture invocation, no memory directory.
        self.assertFalse(self.store.observations.parent.exists())
        # Signal branch: use the same source already available to project update.
        self.capture(self.obs(scope="project:alpha"))
        self.assertEqual(snapshot, index.read_bytes())
        p = self.payload(observations=[self.obs(sources=[])])
        with self.assertRaises(m.MemoryError):
            self.store.prepare(p)
        self.assertEqual(snapshot, index.read_bytes())


if __name__ == "__main__":
    unittest.main()
