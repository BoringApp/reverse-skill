"""Offline index generation checks; temporary Git repositories only."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'extract-summaries.py'
spec = importlib.util.spec_from_file_location('extract_summaries', SCRIPT)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)

    def skill(self, name, text, tracked=True):
        path = self.root / 'skills' / name / 'SKILL.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode('utf-8-sig'))
        if tracked:
            subprocess.run(['git', '-C', str(self.root), 'add', str(path)], check=True)
        return path

    def test_tracked_scope_nested_paths_and_frontmatter(self):
        self.skill('zeta', '---\r\nname: zeta\r\ndescription: A | B\r\n---\r\n')
        self.skill('alpha/nested', '---\nname: nested\ndescription: |\n  First line\n  Second line\n---\n')
        self.skill('local-only', '---\nname: private\n---\n', tracked=False)
        self.skill('ops/internal', '---\nname: excluded\n---\n')
        content, count = generator.generate(self.root)
        self.assertEqual(count, 2)
        self.assertLess(content.index('[nested]'), content.index('[zeta]'))
        self.assertIn('| First line |', content)
        self.assertIn(r'A \| B', content)
        self.assertIn('skills/alpha/nested/', content)
        self.assertNotIn('private', content)
        self.assertNotIn('excluded', content)
        self.assertNotIn('\r', content)

    def test_fallback_description_and_utf16_limit(self):
        missing = self.skill('missing', '# no frontmatter\n')
        self.assertEqual(generator.summary(missing, self.root / 'skills')[:2], ('missing', '(无摘要)'))
        long = self.skill('long', '---\nname: long\ndescription: ' + '😀' * 79 + 'abc\n---\n')
        desc = generator.summary(long, self.root / 'skills')[1]
        self.assertEqual(desc, '😀' * 78 + '\ufffd...')


if __name__ == '__main__':
    unittest.main()
