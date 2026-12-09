#!/usr/bin/env python3
import unittest
from podspec_utils import bump_podspec_version, read_podspec_version

SAMPLE = '''
Pod::Spec.new do |s|
  s.name = "YCFoo"
  s.version = "1.0.0"
  s.summary = "x"
end
'''

class TestBumpPodspec(unittest.TestCase):
    def test_read_version(self):
        self.assertEqual(read_podspec_version(SAMPLE), "1.0.0")
        self.assertEqual(read_podspec_version('spec.version = "0.1.0"\n'), "0.1.0")

    def test_read_version_missing_raises(self):
        with self.assertRaises(ValueError):
            read_podspec_version('s.name = "X"\n')

    def test_bump_when_mismatch(self):
        out, matched = bump_podspec_version(SAMPLE, "1.2.3")
        self.assertFalse(matched)
        self.assertIn('s.version = "1.2.3"', out)

    def test_already_matched(self):
        out, matched = bump_podspec_version(SAMPLE, "1.0.0")
        self.assertTrue(matched)
        self.assertEqual(out, SAMPLE)

    def test_spec_version_prefix(self):
        content = 'spec.version = "0.1.0"\n'
        out, matched = bump_podspec_version(content, "0.2.0")
        self.assertFalse(matched)
        self.assertIn('spec.version = "0.2.0"', out)

    def test_missing_version_raises(self):
        with self.assertRaises(ValueError):
            bump_podspec_version("s.name = \"X\"\n", "1.0.0")

if __name__ == "__main__":
    unittest.main()
