import hashlib
import json
from pathlib import Path
import stat
import unittest


ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "skills" / "vendor"
REFERENCE_LICENSES = {
    "plannotator-visual-explainer": "Apache-2.0",
    "visual-explainer": "MIT",
    "humanizer-ja": "MIT",
}


class ReviewVendorTest(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((VENDOR / "manifest.json").read_text(encoding="utf-8"))
        self.references = self.manifest["references"]

    def test_vendor_contains_only_declared_text_files(self):
        self.assertEqual(set(self.references), set(REFERENCE_LICENSES))
        expected = {"README.md", "manifest.json"}
        for name, reference in self.references.items():
            expected.update(f"{name}/{path}" for path in reference["files"])

        actual = set()
        for path in VENDOR.rglob("*"):
            self.assertFalse(path.is_symlink(), path)
            self.assertNotIn(path.name.casefold(), {"skill.md", "agents.md", "claude.md"})
            if path.is_dir():
                continue
            mode = path.stat().st_mode
            self.assertTrue(stat.S_ISREG(mode), path)
            self.assertEqual(mode & 0o111, 0, path)
            self.assertTrue(
                path.name in {"LICENSE", "NOTICE", "manifest.json"}
                or path.name.endswith((".md", ".html.txt")),
                path,
            )
            path.read_text(encoding="utf-8")
            actual.add(path.relative_to(VENDOR).as_posix())

        self.assertEqual(actual, expected)

    def test_provenance_and_local_sha256(self):
        self.assertEqual(self.manifest["schema_version"], 1)
        for name, reference in self.references.items():
            with self.subTest(reference=name):
                self.assertEqual(reference["license"], REFERENCE_LICENSES[name])
                self.assertRegex(reference["revision"], r"\A[0-9a-f]{40}\Z")
                files = reference["files"]
                self.assertEqual(Path(files["REFERENCE.md"]["source_path"]).name, "SKILL.md")
                self.assertIn("LICENSE", files)
                if reference["license"] == "Apache-2.0":
                    self.assertIn("NOTICE", files)

                source_paths = {record["source_path"] for record in files.values()}
                omitted = {}
                for reason, paths in reference["excluded"].items():
                    self.assertTrue(reason)
                    self.assertTrue(paths)
                    self.assertFalse(omitted.keys() & paths.keys())
                    for path, digest in paths.items():
                        self.assertRegex(digest, r"\A[0-9a-f]{64}\Z", path)
                    omitted.update(paths)
                self.assertFalse(source_paths & omitted.keys())

                for path, record in files.items():
                    with self.subTest(file=path):
                        data = (VENDOR / name / path).read_bytes()
                        self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])

    def test_pinned_references_remain_disabled_in_candidates(self):
        registry = json.loads((ROOT / "config" / "candidates.json").read_text(encoding="utf-8"))
        candidates = {item["id"]: item for item in registry["candidates"]}
        for name, reference in self.references.items():
            with self.subTest(reference=name):
                candidate = candidates[name]
                self.assertIs(candidate["enabled"], False)
                self.assertEqual(candidate["status"], "candidate")
                self.assertEqual(candidate["source"], reference["source"])
                self.assertEqual(candidate["revision"], reference["revision"])


if __name__ == "__main__":
    unittest.main()
