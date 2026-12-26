"""Shared build tools are replaced whole and only when they differ."""
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from setup import fetch, install


class ToolInstall(unittest.TestCase):
    def test_same_contents_are_left_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tool"
            install(b"one", path, 0o755)
            before = path.stat()
            install(b"one", path, 0o755)
            self.assertEqual((path.stat().st_ino, path.stat().st_mtime_ns), (before.st_ino, before.st_mtime_ns))

    def test_a_changed_tool_is_restored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tool"
            path.write_bytes(b"damaged")
            with path.open("rb") as running:
                install(b"good", path, 0o755)
                self.assertEqual(running.read(), b"damaged")
            self.assertEqual((path.read_bytes(), path.stat().st_mode & 0o777), (b"good", 0o755))
            self.assertEqual([p.name for p in Path(folder).iterdir()], ["tool"])

    def test_checksum_failure_preserves_existing_tool_and_cleans_up(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tool"
            path.write_bytes(b"previous")
            spec = dict(url="https://example.invalid/tool", sha256=hashlib.sha256(b"good").hexdigest())
            with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(b"partial")):
                with self.assertRaisesRegex(RuntimeError, "Checksum mismatch"):
                    fetch(spec, path, 0o755)
            self.assertEqual(path.read_bytes(), b"previous")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_concurrent_downloads_use_distinct_temporary_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tool"
            spec = dict(url="https://example.invalid/tool", sha256=hashlib.sha256(b"good").hexdigest())

            class Overlap(io.BytesIO):
                def __exit__(self, *args):
                    # A second setup finishes while the first download is waiting for verification.
                    fetch(spec, path, 0o755)
                    return super().__exit__(*args)

            with mock.patch("urllib.request.urlopen", side_effect=[Overlap(b"good"), io.BytesIO(b"good")]):
                fetch(spec, path, 0o755)
            self.assertEqual((path.read_bytes(), path.stat().st_mode & 0o777), (b"good", 0o755))
            self.assertEqual(list(path.parent.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
