"""bin/view-check prints the faults the library finds."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

from tests import _paths

CLI = os.path.join(_paths.ROOT, "bin", "view-check")


def run(*args):
    return subprocess.run([sys.executable, CLI, *args], capture_output=True, text=True)


class Cli(unittest.TestCase):
    def test_sound_and_broken(self):
        with tempfile.TemporaryDirectory() as out:
            with open(os.path.join(out, "view.json"), "w") as f:
                json.dump({"title": "T", "built_from": "a"}, f)
            done = run(out)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            with open(os.path.join(out, "view.json"), "w") as f:
                json.dump({"title": "T", "built_from": "a", "docs": [{"file": "x.html"}]}, f)
            done = run(out)
            self.assertEqual(done.returncode, 1)
            self.assertIn('docs[0].file "x.html" is not a file inside the folder', done.stdout)

    def test_usage(self):
        self.assertEqual(run().returncode, 2)
        self.assertEqual(run("a", "b").returncode, 2)
        self.assertEqual(run("--help").returncode, 0)


if __name__ == "__main__":
    unittest.main()
