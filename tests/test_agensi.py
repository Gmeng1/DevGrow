"""Check the marketplace boundary with synthetic inputs and disposable outputs."""
import json
from io import BytesIO
from pathlib import Path
from struct import unpack
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools.build_agensi import MEDIA, ROOT, SOURCE, ZIP_NAME, build, listing, package, page


class AgensiRelease(unittest.TestCase):
    def test_archive_is_standalone_and_reproducible(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)
            src = base / "input"
            src.mkdir()
            original = (SOURCE / "devgrow.md").read_bytes()
            (src / "devgrow.md").write_bytes(original)
            # No discovery of sibling files, even if a local preview or notes exist.
            for name in ("state.json", ".env", "SKILL.md", "debug.py", "profile.html"):
                (src / name).write_text("example-private", encoding="utf-8")
            first = package(src)
            self.assertEqual(first, package())
            with ZipFile(BytesIO(first)) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(z.namelist(), ["SKILL.md", "LICENSE"])
                self.assertEqual(z.read("SKILL.md"), original)
                self.assertEqual(z.read("LICENSE"), (ROOT / "LICENSE").read_bytes())
                self.assertNotIn(b"example-private", b"".join(z.read(n) for n in z.namelist()))
                for entry in z.infolist():
                    self.assertFalse((entry.external_attr >> 16) & 0o111)

    def test_invalid_skill_and_local_dependencies_stop_the_build(self):
        skill = (SOURCE / "devgrow.md").read_text(encoding="utf-8")
        bad_inputs = [
            skill.split("---", 2)[2], skill.replace("name: devgrow", "name: other"),
            skill.partition("\n---\n")[0] + "\n---",
            skill + "\nRead [notes](references/journal.md).",
            skill + "\nRun scripts/devgrow.py",
            skill + "\nOpen https://example.org",
        ]
        with TemporaryDirectory() as folder:
            source = Path(folder)
            for bad in bad_inputs:
                with self.subTest(input=bad[-45:]), self.assertRaises(ValueError):
                    (source / "devgrow.md").write_text(bad, encoding="utf-8")
                    package(source)

    def test_listing_rejects_incomplete_or_paid_submission(self):
        sample = json.loads((SOURCE / "listing.json").read_text(encoding="utf-8"))
        with TemporaryDirectory() as folder:
            src = Path(folder)
            for f in ("about.md", "example.md"):
                (src / f).write_bytes((SOURCE / f).read_bytes())
            for key, wrong in [
                ("name", "x" * 61), ("summary", "x" * 301), ("actions", ["One", "Two"]),
                ("actions", ["One"] * 7), ("summary", "Go to https://example.org"),
                ("price", "Subscription"), ("categories", ["x"] * 4)
            ]:
                with self.subTest(field=key), self.assertRaises(ValueError):
                    (src / "listing.json").write_text(json.dumps({**sample, key: wrong}), encoding="utf-8")
                    listing(src)

    def test_output_can_move_without_the_checkout(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder) / "release"
            command = [sys.executable, "-B", str(ROOT / "tools/build_agensi.py"), "--out-dir", str(dest)]
            subprocess.run(command, cwd=folder, check=True, capture_output=True)
            blob = (dest / ZIP_NAME).read_bytes()
            self.assertEqual(build(dest).read_bytes(), blob)
            html = (dest / "listing.html").read_text(encoding="utf-8")
            self.assertEqual(page(), html)
            self.assertNotIn(str(ROOT), html)
            data = json.loads(html.split('id="data">', 1)[1].split("</script>", 1)[0])
            self.assertEqual(data, listing())
            self.assertEqual(data["images"], list(MEDIA[1:]))
            for name in MEDIA:
                raw = (dest / "media" / name).read_bytes()
                self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
                size = (512, 512) if name == "logo.png" else (1200, 675)
                self.assertEqual(unpack(">II", raw[16:24]), size)


if __name__ == "__main__":
    unittest.main()
