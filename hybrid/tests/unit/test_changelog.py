"""Run with python hybrid/tests/unit/test_changelog.py from the fork root."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from changelog import HEADING, ROOT, render


class ChangelogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / 'CHANGELOG-JAVA7.md'
        shutil.copy(ROOT / self.source.name, self.source)
        pin = json.loads((ROOT / 'base.json').read_text('utf8'))
        self.current = f"{pin['version']}-r{pin['revision']}"
        self.upstream = b'# Original\r\n\r\nUnchanged\r\n'

    def build(self):
        return render(self.current, self.upstream, self.root)

    def test_single_history_and_upstream(self):
        data = self.build()
        self.assertTrue(data.endswith(self.upstream))
        self.assertEqual(data.count(self.upstream), 1)
        fork = data[:-len(self.upstream)].decode()
        self.assertTrue(fork.startswith('# Java Hybrid — Change Log'))
        self.assertEqual(HEADING.findall(fork), HEADING.findall(self.source.read_text('utf8')))
        self.assertNotIn('<details>', fork)
        self.assertNotIn('<summary>', fork)
        self.assertNotIn('](patches/', fork)

    def test_independent_of_ui_catalogs(self):
        original = self.build()
        (self.root / 'i18n').mkdir()
        (self.root / 'i18n' / 'pt-br.json').write_text('{}', 'utf8')
        (self.root / 'CHANGELOG-JAVA7.pt-br.md').write_text('Teste', 'utf8')
        self.assertEqual(original, self.build())

    def test_missing_or_duplicate_revision(self):
        original = self.source.read_text('utf8')
        heading = original.splitlines()[2]
        for text in [original.replace(self.current, 'missing', 1),
                     original + '\n' + heading + '\n * build - Duplicate entry.',
                     '# Change Log\n\n' + heading + '\nUncategorized entry.']:
            self.source.write_text(text, 'utf8')
            with self.assertRaises(ValueError):
                self.build()


if __name__ == '__main__':
    unittest.main()
