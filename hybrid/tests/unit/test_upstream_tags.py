"""Exercise the manual check without network or credentials."""
import unittest

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from upstream_tags import compare_tags


def refs(*tags):
    return '\n'.join('a' * 40 + '\trefs/tags/' + tag for tag in tags)


class UpstreamTagTests(unittest.TestCase):
    def test_current(self):
        report = compare_tags(refs('v1.9.0', 'v1.10.0-rc1', 'nightly'), '1.9.0', '1.9.0')
        self.assertEqual(report['status'], 'current')
        self.assertEqual(report['newTags'], [])

    def test_multiple_releases(self):
        tags = refs('v1.9.1', 'v1.10.0', 'v1.9.0')
        report = compare_tags(tags, '1.9.0', '1.10.0')
        self.assertTrue(report['needsAdaptation'])
        self.assertEqual(report['newTags'], ['v1.10.0', 'v1.9.1'])
        self.assertEqual(report['latestTag'], 'v1.10.0')

    def test_sources_can_publish_in_either_order(self):
        for tags, catalog, expected in [
            (refs('v1.9.0', 'v1.10.0'), '1.9.0', 'waiting-for-vsix'),
            (refs('v1.9.0'), '1.10.0', 'waiting-for-tag'),
        ]:
            report = compare_tags(tags, '1.9.0', catalog)
            self.assertEqual(report['status'], expected)
            self.assertFalse(report['needsAdaptation'])

    def test_missing_base_is_an_error(self):
        with self.assertRaises(ValueError):
            compare_tags('', '1.9.0', '1.9.0')


if __name__ == '__main__':
    unittest.main()
