"""Integrity and regression tests for the code-anti-patterns skill package."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import build_references
import package_release
import scan_blindspots


class SkillMetadataAndReferencesTests(unittest.TestCase):
    def test_frontmatter_and_package_version_match(self) -> None:
        meta = package_release.parse_skill_metadata(SKILL_ROOT / "SKILL.md")
        self.assertEqual(meta.name, "code-anti-patterns")
        self.assertLessEqual(len(meta.description), 1024)
        package_release.verify_package_version(SKILL_ROOT, meta.version)

    def test_skill_md_relative_pointers_exist(self) -> None:
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        pointers = re.findall(r"`((?:references|scripts)/[^`\s*]+\.(?:md|py))`", text)
        self.assertGreaterEqual(len(pointers), 18)
        for rel in pointers:
            self.assertTrue((SKILL_ROOT / rel).is_file(), f"Missing pointer target: {rel}")

    def test_all_reference_packs_pass_sha256_check(self) -> None:
        self.assertEqual(build_references.check(), 0)


class ScanBlindspotsTests(unittest.TestCase):
    def test_detects_python_rust_ts_and_test_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prod_py = root / "app" / "service.py"
            prod_py.parent.mkdir(parents=True)
            prod_py.write_text(
                "import sys\n"
                "def run(obj: object) -> None:  # type: ignore\n"
                "    _ = getattr(sys, 'frozen', False)\n"
                "    _ = getattr(obj, 'missing', None)\n"
                "    try:\n"
                "        _ = obj.value\n"
                "    except AttributeError:\n"
                "        pass\n",
                encoding="utf-8",
            )
            test_py = root / "tests" / "test_service.py"
            test_py.parent.mkdir(parents=True)
            mock_lines = ["    _ = MagicMock()" for _ in range(25)]
            test_py.write_text(
                "\n".join(["import time", "def test_slow() -> None:", "    time.sleep(0.5)", *mock_lines]) + "\n",
                encoding="utf-8",
            )
            rust_src = root / "src" / "lib.rs"
            rust_src.parent.mkdir(parents=True)
            rust_src.write_text(
                "pub fn f(x: Option<i32>) -> i32 { x.unwrap() }\n"
                "#[cfg(test)]\nmod tests {\n    fn ok() { let _ = Some(1).unwrap(); }\n}\n",
                encoding="utf-8",
            )
            ts_src = root / "src" / "index.ts"
            ts_src.write_text("export const v = (x as any).id;\n", encoding="utf-8")
            ignored = root / "recovered" / "dump.py"
            ignored.parent.mkdir(parents=True)
            ignored.write_text("try:\n    pass\nexcept Exception:\n    pass\n", encoding="utf-8")

            files = scan_blindspots._collect_files([root], root, ())
            findings = scan_blindspots.scan_files(files, root)
            rules_by_path = scan_blindspots.aggregate_counts(findings)

            self.assertEqual(
                rules_by_path["app/service.py"],
                {
                    "ANY-ESCAPE-HATCH": 1,
                    "PY-ATTR-FALLBACK": 1,
                    "PY-DYNAMIC-ATTR": 1,
                    "PY-SILENT-EXCEPT": 1,
                },
            )
            self.assertEqual(
                rules_by_path["tests/test_service.py"],
                {"TEST-MOCK-DENSITY": 1, "TEST-REAL-SLEEP": 1},
            )
            self.assertEqual(rules_by_path["src/lib.rs"], {"ANY-ESCAPE-HATCH": 1})
            self.assertEqual(rules_by_path["src/index.ts"], {"ANY-ESCAPE-HATCH": 1})
            self.assertNotIn("recovered/dump.py", rules_by_path)

    def test_bidirectional_ratchet_states(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "mod.py"
            baseline = root / "baseline.json"
            target.write_text("try:\n    x = 1\nexcept Exception:\n    pass\n", encoding="utf-8")

            self.assertEqual(scan_blindspots.main([str(root), "--update-baseline", str(baseline)]), 0)
            self.assertEqual(scan_blindspots.main([str(root), "--baseline", str(baseline), "--strict-ratchet"]), 0)

            target.write_text(
                "try:\n    x = 1\nexcept Exception:\n    pass\n"
                "try:\n    y = 2\nexcept Exception:\n    pass\n",
                encoding="utf-8",
            )
            self.assertEqual(scan_blindspots.main([str(root), "--baseline", str(baseline)]), 1)

            target.write_text("x = 1\n", encoding="utf-8")
            self.assertEqual(scan_blindspots.main([str(root), "--baseline", str(baseline)]), 0)
            self.assertEqual(scan_blindspots.main([str(root), "--baseline", str(baseline), "--strict-ratchet"]), 1)


class PackageReleaseTests(unittest.TestCase):
    def test_reproducible_release_artifacts_and_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_a = Path(tmp) / "a"
            out_b = Path(tmp) / "b"
            base = "https://github.com/daojiAnime/code-anti-patterns/releases/download/v2.0.0"
            package_release.build_release(SKILL_ROOT, out_a, base)
            package_release.build_release(SKILL_ROOT, out_b, base)

            self.assertEqual(
                (out_a / "code-anti-patterns.tar.gz").read_bytes(),
                (out_b / "code-anti-patterns.tar.gz").read_bytes(),
            )
            self.assertEqual(
                (out_a / "code-anti-patterns.zip").read_bytes(),
                (out_b / "code-anti-patterns.zip").read_bytes(),
            )
            index = json.loads((out_a / "index.json").read_text(encoding="utf-8"))
            self.assertEqual(index["$schema"], "https://schemas.agentskills.io/discovery/0.2.0/schema.json")
            self.assertEqual(len(index["skills"]), 1)
            entry = index["skills"][0]
            self.assertEqual(entry["name"], "code-anti-patterns")
            self.assertEqual(entry["type"], "archive")
            self.assertTrue(entry["digest"].startswith("sha256:"))
            self.assertTrue((out_a / "SHA256SUMS.txt").is_file())


if __name__ == "__main__":
    unittest.main()
