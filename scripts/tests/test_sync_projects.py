import contextlib
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sync_projects as sync


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / 'projects' / 'sample' / 'PROJECT.md'
        self.project.parent.mkdir(parents=True)
        self.index = self.root / 'projects' / 'INDEX.md'
        self.project.write_text(
            '---\nl0: 測試專案\ndescription: 原始摘要\nsource_root: null\n'
            'status: 待確認\nlast_updated: 2026-11-30\n---\n\n# Sample\n\n'
            + '\n\n'.join('## ' + h + '\n\n保留原始內容。' for h in sync.HEADINGS),
            encoding='utf-8')
        self.index.write_text(
            '---\nl0: 專案索引\nlast_reviewed: 2026-11-29\n---\n\n# Index\n\n'
            '保留前言。\n\n' + sync.HEADER + '\n| --- | --- | --- | --- |\n'
            '| old | old | old | old |\n\n保留結尾。\n', encoding='utf-8-sig')

    def run_sync(self, *args):
        with contextlib.redirect_stdout(StringIO()), contextlib.redirect_stderr(StringIO()):
            return sync.main(['--root', str(self.root), '--date', '2026-11-30', *args])

    def test_readonly_then_write_and_idempotence(self):
        before_index = self.index.read_bytes()
        before_project = self.project.read_bytes()
        self.assertEqual(self.run_sync('--check'), 1)
        self.assertEqual(before_index, self.index.read_bytes())
        self.assertEqual(self.run_sync('--write'), 0)
        result = self.index.read_bytes()
        self.assertIn('保留前言。', result.decode('utf-8'))
        self.assertIn('保留結尾。', result.decode('utf-8'))
        self.assertEqual(before_project, self.project.read_bytes())
        self.assertEqual(self.run_sync('--check'), 0)
        self.assertEqual(self.run_sync('--write', '--date', '2026-12-01'), 0)
        self.assertEqual(result, self.index.read_bytes())

    def test_status_summary_date_propagate_and_escape(self):
        text = self.project.read_text(encoding='utf-8').replace('status: 待確認', 'status: 暫停')
        text = text.replace('description: 原始摘要', 'description: "A | B <tag>"')
        text = text.replace('last_updated: 2026-11-30', 'last_updated: 2026-12-01')
        self.project.write_text(text, encoding='utf-8')
        self.assertEqual(self.run_sync('--write'), 0)
        output = self.index.read_text(encoding='utf-8')
        self.assertIn('| 暫停 | A &#124; B &lt;tag&gt; | 2026-12-01 |', output)

    def test_bad_metadata_does_not_write(self):
        original = self.project.read_text(encoding='utf-8')
        before = self.index.read_bytes()
        for bad in [original.replace('description: 原始摘要\n', ''),
                    original.replace('status: 待確認', 'status: invalid'),
                    original.replace('last_updated: 2026-11-30', 'last_updated: 2026-02-30'),
                    original.replace('status: 待確認', 'status: 待確認\nstatus: 暫停'),
                    original.replace('description: 原始摘要', 'description: |\n  multiline')]:
            with self.subTest(bad=bad):
                self.project.write_text(bad, encoding='utf-8')
                self.assertEqual(self.run_sync('--write'), 2)
                self.assertEqual(before, self.index.read_bytes())

    def test_empty_projects_and_ambiguous_index_do_not_write(self):
        before = self.index.read_bytes()
        self.project.unlink()
        self.assertEqual(self.run_sync('--write'), 2)
        self.assertEqual(before, self.index.read_bytes())

    def test_multiple_projects_and_duplicate_table(self):
        extra = self.root / 'projects' / 'another' / 'PROJECT.md'
        extra.parent.mkdir()
        extra.write_bytes(self.project.read_bytes())
        self.assertEqual(self.run_sync('--write'), 0)
        text = self.index.read_text(encoding='utf-8')
        self.assertLess(text.index('[another]'), text.index('[sample]'))
        self.index.write_text(text + '\n' + sync.HEADER + '\n| --- | --- | --- | --- |\n', encoding='utf-8')
        before = self.index.read_bytes()
        self.assertEqual(self.run_sync('--write'), 2)
        self.assertEqual(before, self.index.read_bytes())


if __name__ == '__main__':
    unittest.main()
