"""Only opted-in timeouts retry. Preserve diagnostics and isolate attempts."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from tool_runner import run

COUNT = "echo x >> calls; "


class ToolRunner(unittest.TestCase):
    def calls(self, script, error=None, **options):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            args = ["sh", "-c", COUNT + script], folder, folder / "log"
            if error:
                with self.assertRaisesRegex(RuntimeError, error):
                    run(*args, limit=0.5, **options)
            else:
                run(*args, limit=0.5, **options)
            return len((folder / "calls").read_text().split())

    def test_success_runs_once(self):
        self.assertEqual(1, self.calls("true", attempts=3))

    def test_error_is_not_repeated(self):
        self.assertEqual(1, self.calls("exit 3", "exited 3", attempts=3))

    def test_default_timeout_runs_once(self):
        self.assertEqual(1, self.calls("sleep 30", "timed out"))

    def test_retry_preserves_diagnostics_and_removes_stale_output(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            output, log = folder / "compiled.s", folder / "compile.log"
            output.write_text("previous build")
            script = """test ! -e compiled.s || exit 2
                if [ ! -f started ]; then
                    touch started
                    echo partial > compiled.s
                    echo first
                    sleep 30
                fi
                echo second >&2
                echo complete > compiled.s"""
            run(["sh", "-c", script], folder, log, limit=0.5, attempts=3, fresh_output=output)
            self.assertEqual(output.read_text(), "complete\n")
            self.assertIn("first\n\nAttempt 1/3 timed out", log.read_text())
            self.assertTrue(log.read_text().endswith("second\n"))

    def test_endless_stall_fails(self):
        self.assertEqual(3, self.calls("sleep 30", "timed out", attempts=3))


if __name__ == "__main__":
    unittest.main()
