import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_public as check
import demo
import export_public as export
import init_workspace as init

ROOT = Path(__file__).resolve().parents[2]


class PublicTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "source"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "scripts/example.py").write_bytes(b"print('example')\r\n")
        (self.root / "public-edition").mkdir()
        self.manifest = {"version": 1, "files": [{"source": "scripts/example.py",
                         "destination": "scripts/example.py", "purpose": "Synthetic helper"}]}
        self.output = self.base / "candidate"
        self.save()

    def save(self, manifest=None):
        (self.root / "public-edition/manifest.json").write_bytes(export.json_bytes(manifest or self.manifest))

    def test_reproducible_and_private_canary(self):
        for name in ["rules/USER.md", "projects/private/PROJECT.md", "memory/operations/backup.md",
                     "contexts/work_logs/private.md", ".git/config", "untracked.json"]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("PRIVATE-CANARY", encoding="utf-8")
        first = export.export(self.root, self.output)
        second_dir = self.base / "again"
        self.assertEqual(first, export.export(self.root, second_dir))
        self.assertEqual((self.output / export.RECEIPT).read_bytes(), (second_dir / export.RECEIPT).read_bytes())
        self.assertEqual((self.output / "scripts/example.py").read_bytes(), b"print('example')\n")
        for p in self.output.rglob("*"):
            if p.is_file():
                self.assertNotIn(b"PRIVATE-CANARY", p.read_bytes())
                self.assertNotIn(str(self.root).encode(), p.read_bytes())
        self.assertEqual((self.root / "rules/USER.md").read_text(), "PRIVATE-CANARY")

    def test_forbidden_missing_and_malformed_sources(self):
        for source in ["rules/USER.md", "memory/OBSERVATIONS.md", "projects/demo/PROJECT.md",
                       "openspec/changes/a/spec.md", "scripts/../rules/USER.md", "scripts/missing.py",
                       "scripts/.env", "scripts/.git/config", "scripts/linear.yml", "scripts/*"]:
            with self.subTest(source=source):
                manifest = copy.deepcopy(self.manifest)
                manifest["files"][0]["source"] = source
                self.save(manifest)
                with self.assertRaises((ValueError, OSError)):
                    export.export(self.root, self.output)
                self.assertFalse(self.output.exists())

    def test_destination_paths_and_collisions(self):
        invalid = ["../outside", "/absolute", "a\\b", "C:" + "/escape", "a//b", "a/./b",
                   "a:stream", "NUL.txt", "name.", "name ", ".git/config", "memory/operations/a",
                   "openspec/changes/a/spec.md", export.RECEIPT, export.PARTIAL_RECEIPT,
                   "scripts/example.py/child", "SCRIPTS/EXAMPLE.PY", "SCRIPTS/other.py"]
        for target in invalid:
            with self.subTest(target=target):
                manifest = copy.deepcopy(self.manifest)
                manifest["files"].append(dict(manifest["files"][0], destination=target))
                self.save(manifest)
                with self.assertRaises(ValueError):
                    export.export(self.root, self.output)
                self.assertFalse(self.output.exists())

    def test_existing_and_overlapping_output(self):
        self.output.mkdir()
        marker = self.output / "keep"
        marker.write_bytes(b"unchanged")
        for output in [self.output, self.root, self.root / "nested", self.base]:
            with self.subTest(output=output), self.assertRaises(ValueError):
                export.export(self.root, output)
        self.assertEqual(marker.read_bytes(), b"unchanged")

    def directory_link(self, link, target):
        if os.name == "nt":
            result = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
            self.assertEqual(result.returncode, 0, "Could not create junction fixture")
            self.addCleanup(lambda: os.rmdir(link) if link.exists() else None)
        else:
            link.symlink_to(target, target_is_directory=True)

    @unittest.skipUnless(os.name == "nt", "Windows short-name aliases only")
    def test_windows_short_alias_cannot_bypass_overlap_guard(self):
        import ctypes
        folder = self.base / "long directory name for alias regression"
        folder.mkdir()
        buffer = ctypes.create_unicode_buffer(32768)
        length = ctypes.windll.kernel32.GetShortPathNameW(str(folder), buffer, len(buffer))
        self.assertTrue(0 < length < len(buffer), "Cannot inspect Windows path alias")
        alias = Path(buffer.value)
        if alias == folder:
            self.skipTest("8.3 alias creation disabled on this volume")
        for output in [alias, alias / "nested"]:
            with self.subTest(output=output), self.assertRaises(ValueError):
                export.destination(folder, output)
        self.assertEqual(list(folder.iterdir()), [])

    def test_linked_source_and_output_parent_rejected(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "secret.py").write_bytes(b"PRIVATE-CANARY")
        link = self.root / "scripts/linked"
        self.directory_link(link, outside)
        self.manifest["files"][0]["source"] = "scripts/linked/secret.py"
        self.save()
        with self.assertRaises(ValueError):
            export.export(self.root, self.output)
        self.manifest["files"][0]["source"] = "scripts/example.py"
        self.save()
        output_link = self.base / "redirect"
        self.directory_link(output_link, outside)
        with self.assertRaises(ValueError):
            export.export(self.root, output_link / "new")
        self.assertFalse((outside / "new").exists())
        self.assertFalse(self.output.exists())

    def test_hardlinked_source_rejected(self):
        os.link(self.root / "scripts/example.py", self.base / "alias")
        with self.assertRaises(ValueError):
            export.export(self.root, self.output)

    def test_duplicate_json_and_malformed_manifest(self):
        path = self.root / "public-edition/manifest.json"
        path.write_text('{"version":1,"version":1,"files":[]}', encoding="utf-8")
        with self.assertRaises(ValueError):
            export.export(self.root, self.output)
        for config in [{"version": 1, "files": []}, {"version": 1, "files": [None]},
                       {"version": 99, "files": self.manifest["files"]}]:
            self.save(config)
            with self.assertRaises(ValueError):
                export.export(self.root, self.output)
        self.assertFalse(self.output.exists())

    def test_io_failure_has_no_success_receipt_or_source_change(self):
        before = (self.root / "scripts/example.py").read_bytes()
        original = Path.open

        def fail(path, *args, **kwargs):
            if path == self.output / "scripts/example.py":
                raise OSError("Synthetic full disk")
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", fail), self.assertRaises(OSError):
            export.export(self.root, self.output)
        self.assertFalse((self.output / export.RECEIPT).exists())
        self.assertEqual((self.root / "scripts/example.py").read_bytes(), before)

    def test_initialization_verifies_receipt_and_ignores_unlisted_data(self):
        export.export(self.root, self.output)
        (self.output / ".git").mkdir()
        (self.output / ".git/config").write_text("PRIVATE-CANARY")
        (self.output / "extra.json").write_text("PRIVATE-CANARY")
        private = self.base / "private"
        init.initialize(self.output, private)
        self.assertFalse((private / ".git").exists())
        self.assertFalse((private / "extra.json").exists())
        with self.assertRaises(ValueError):
            init.initialize(self.output, private)
        with self.assertRaises(ValueError):
            init.initialize(self.output, self.output / "nested")
        (self.output / "scripts/example.py").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            init.initialize(self.output, self.base / "tampered")
        self.assertFalse((self.base / "tampered").exists())

    def test_receipt_failure_leaves_no_success_marker(self):
        original = Path.rename

        def fail(path, target):
            if path.name == export.PARTIAL_RECEIPT:
                raise OSError("Synthetic receipt failure")
            return original(path, target)

        with patch.object(Path, "rename", fail), self.assertRaises(OSError):
            export.export(self.root, self.output)
        self.assertFalse((self.output / export.RECEIPT).exists())
        self.assertTrue((self.output / export.PARTIAL_RECEIPT).exists())
        with self.assertRaises(OSError):
            init.initialize(self.output, self.base / "private")

    def test_malicious_receipt_cannot_copy_outside_files(self):
        export.export(self.root, self.output)
        marker = self.base / "private.txt"
        marker.write_bytes(b"PRIVATE-CANARY")
        receipt = {"version": 1, "files": {"../private.txt": export.digest(marker.read_bytes())}}
        (self.output / export.RECEIPT).write_bytes(export.json_bytes(receipt))
        with self.assertRaises(ValueError):
            init.initialize(self.output, self.base / "private")
        self.assertFalse((self.base / "private").exists())

    def test_scanner_reports_labels_without_echoing_secret(self):
        token = "lin_" + "api_" + "x" * 32
        data = (token + " https://" + "linear.app/example/issue/DEMO-1 " + "C:" + "/Us" + "ers/example/private").encode()
        result = check.scan({"fixture.txt": data})
        self.assertEqual(len(result), 3)
        self.assertNotIn(token, str(result))
        self.assertTrue(check.scan({"key": ("-----BEGIN " + "PRIVATE KEY-----").encode()}))

    def test_internal_links_and_fragments(self):
        files = {"README.md": b"# Home\n\n[ok](docs/a.md#section)\n", "docs/a.md": b"# Section\n"}
        self.assertEqual(check.links(self.root, files), [])
        for target in ["absent.md", "../escape.md", "docs/a.md#missing", "file:///outside"]:
            files["README.md"] = f"[broken]({target})".encode()
            self.assertTrue(check.links(self.root, files))

    def test_full_candidate_and_bilingual_walkthrough(self):
        # The same integration test runs in both the private source and public candidate.
        if (ROOT / "public-edition/manifest.json").is_file():
            export.export(ROOT, self.output)
        else:
            export.write_bundle(ROOT, self.output, export.bundle(ROOT))
        self.assertEqual(check.check(self.output)["checks"], "pass")
        result = demo.run(self.output)
        self.assertEqual({result[key] for key in ["index", "capture", "replay", "conflict", "resume", "rollback"]}, {"pass"})
        import re
        commands = []
        for language in ["en", "zh-TW"]:
            text = (self.output / f"docs/{language}/quickstart.md").read_text(encoding="utf-8")
            commands.append(re.findall(r"(?m)^(?:python|cd) .+$", text))
        self.assertEqual(commands[0], commands[1], "Bilingual command drift")
        # Exercise actual CLI entrypoints from each guide; test suite is already running.
        for language in ["en", "zh-TW"]:
            cwd = self.output
            private = self.base / ("private-" + language)
            for command in commands[0]:
                if "unittest discover" in command:
                    continue  # Avoid recursive invocation; covered by this suite.
                if command.startswith("cd "):
                    cwd = private
                    continue
                args = command.split()[1:]
                args = [str(private) if value == "../loom-private" else value for value in args]
                completed = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True)
                self.assertEqual(completed.returncode, 0, (command, completed.stdout, completed.stderr))
            self.assertTrue((private / "CORE.md").is_file())
        (self.output / "unlisted.txt").write_text("PRIVATE-CANARY")
        with self.assertRaises(ValueError):
            check.check(self.output)


if __name__ == "__main__":
    unittest.main()
