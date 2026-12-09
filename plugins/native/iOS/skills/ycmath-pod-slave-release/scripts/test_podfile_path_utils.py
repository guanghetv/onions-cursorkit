#!/usr/bin/env python3
import unittest
from pathlib import Path
from podfile_path_utils import (
    classify_pod,
    rewrite_path_to_version,
    scan_path_pods,
)

SAMPLE = """
# pod 'Skip', :path => '/tmp/skip'
pod 'YCFoo', '1.0.0'
pod 'YCPlatformVideoPlugins', :path =>'/Users/swain/x/YCPlatformVideoPlugins4'
binary_pod 'YCBiz', :path => '../LocalBiz'
"""

class TestPodfilePathUtils(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify_pod("YCPlatformVideoPlugins"), "platform")
        self.assertEqual(classify_pod("YCH5PlusPlugin"), "business")

    def test_scan_finds_path_only(self):
        refs = scan_path_pods(SAMPLE, repo_root=Path("/repo"))
        names = [r.name for r in refs]
        self.assertEqual(names, ["YCPlatformVideoPlugins", "YCBiz"])
        self.assertEqual(refs[0].kind, "platform")
        self.assertTrue(str(refs[0].path).endswith("YCPlatformVideoPlugins4"))
        self.assertTrue(refs[1].is_binary_pod)
        # brief asserted Path("/repo/LocalBiz"), but '../LocalBiz' vs /repo → /LocalBiz
        self.assertEqual(Path(refs[1].path), Path("/LocalBiz").resolve())

    def test_rewrite_path_to_version(self):
        out, changed = rewrite_path_to_version(
            SAMPLE, "YCPlatformVideoPlugins", "2.14.2"
        )
        self.assertTrue(changed)
        self.assertIn("pod 'YCPlatformVideoPlugins', '2.14.2'", out)
        self.assertNotIn(":path", out.split("YCPlatformVideoPlugins")[1].split("\n")[0])

if __name__ == "__main__":
    unittest.main()
