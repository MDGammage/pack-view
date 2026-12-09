"""view_pack.bundle: the commit, the clean checks, where a bundle is written, view.json, and the viewer's rules."""
import json
import os
import subprocess
import tempfile
import unittest

from tests import _paths  # noqa: F401
from view_pack import bundle
import jig_view
import lab_build_view as lab


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


class Repo(unittest.TestCase):
    """A made-up checkout: one input folder, one generator, one commit."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "checkout")
        os.makedirs(os.path.join(self.root, "register"))
        git(self.tmp.name, "init", "-q", self.root)
        for rel, body in (("register/rows.csv", "id,name\n1,Bench\n"), ("tools/build_view.py", "# gen\n"),
                          ("README.md", "x\n")):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(body)
        git(self.root, "add", "-A")
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "one")
        self.paths = ["register", "tools/build_view.py"]

    def tearDown(self):
        self.tmp.cleanup()

    def test_commit(self):
        full = git(self.root, "rev-parse", "HEAD")
        self.assertEqual(bundle.commit(self.root, short=False), full)
        self.assertEqual(bundle.commit(self.root), git(self.root, "rev-parse", "--short", "HEAD"))
        self.assertEqual(bundle.commit(self.root), lab.built_from(self.root))

    def test_no_commit_is_no_bundle(self):
        empty = os.path.join(self.tmp.name, "empty")
        git(self.tmp.name, "init", "-q", empty)
        with self.assertRaises(bundle.BundleError):
            bundle.commit(empty)
        with self.assertRaises(lab.BuildError):
            lab.built_from(empty)

    def test_clean_and_dirty(self):
        self.assertFalse(bundle.dirty(self.root, self.paths))
        bundle.require_clean(self.root, self.paths)
        with open(os.path.join(self.root, "README.md"), "a") as f:
            f.write("edit outside the inputs\n")
        self.assertFalse(bundle.dirty(self.root, self.paths))
        for rel, how in (("register/rows.csv", "a"), ("register/sub/new.csv", "w"), ("tools/build_view.py", "a")):
            git(self.root, "checkout", "-q", "--", ".")
            git(self.root, "clean", "-qfd", "--", "register")
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            with open(os.path.join(self.root, rel), how) as f:
                f.write("2,Lathe\n")
            self.assertTrue(bundle.dirty(self.root, self.paths), rel)
            with self.assertRaises(bundle.BundleError) as e:
                bundle.require_clean(self.root, self.paths)
            self.assertIn(rel, str(e.exception))

    def test_written_outside_the_checkout(self):
        inside = os.path.join(self.root, "out")
        outside = os.path.join(self.tmp.name, "out")
        for path, folder in ((inside, self.root), (outside, self.root), (self.root, self.root),
                             (self.root + "-other", self.root)):
            self.assertEqual(bundle.inside(path, folder), lab._inside(path, folder), path)
        with self.assertRaises(bundle.BundleError):
            bundle.require_outside(inside, self.root)
        bundle.require_outside(outside, self.root)
        os.symlink(self.root, os.path.join(self.tmp.name, "link"))
        with self.assertRaises(bundle.BundleError):
            bundle.require_outside(os.path.join(self.tmp.name, "link", "out"), self.root)

    def test_require_empty(self):
        out = os.path.join(self.tmp.name, "out")
        bundle.require_empty(out)
        os.makedirs(out)
        bundle.require_empty(out)
        open(os.path.join(out, "x"), "w").close()
        with self.assertRaises(bundle.BundleError):
            bundle.require_empty(out)
        with self.assertRaises(bundle.BundleError):
            bundle.require_empty(os.path.join(out, "x"))


class Writing(unittest.TestCase):
    def test_a_whole_bundle(self):
        with tempfile.TemporaryDirectory() as out:
            src = os.path.join(out, "..", os.path.basename(out) + "-src.glb")
            with open(src, "wb") as f:
                f.write(b"glTF\x02")
            try:
                view = bundle.new("A made-up suite · café", "abc1234")
                bundle.write_text(os.path.join(out, "docs", "rooms.html"), "<p>résumé</p>\n")
                view["docs"].append({"title": "Rooms", "file": "docs/rooms.html"})
                bundle.copy_file(src, os.path.join(out, "model", "m.glb"))
                bundle.write_text(os.path.join(out, "model", "m.index.json"), "{}\n")
                view["models"].append({"key": "m", "title": "M", "file": "model/m.glb", "index": "model/m.index.json"})
                bundle.write_view(out, view)
            finally:
                os.remove(src)
            self.assertEqual(bundle.faults(out), [])
            self.assertEqual(jig_view.faults(out), [])
            with open(os.path.join(out, "view.json"), "rb") as f:
                raw = f.read()
            self.assertEqual(raw, (json.dumps(view, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
            self.assertEqual(list(json.loads(raw)), ["title", "built_from", "docs", "models", "renders"])
            self.assertNotIn(b"\r", raw)
            with self.assertRaises(bundle.BundleError):
                bundle.copy_file(os.path.join(out, "nope.png"), os.path.join(out, "renders", "nope.png"))


BAD_VIEWS = [
    None, [], "x", {}, {"title": "", "built_from": " "}, {"title": 1, "built_from": "a"},
    {"title": "T", "built_from": "a", "docs": "x"},
    {"title": "T", "built_from": "a", "docs": [1, {"file": 2}, {"title": "no file"}]},
    {"title": "T", "built_from": "a", "models": [{"file": "m.glb", "index": 3}]},
    {"title": "T", "built_from": "a", "docs": [{"file": n} for n in (
        "", "/etc/passwd", "a\\b.html", "../x.html", "docs//a.html", "./a.html", "docs/a.exe", "docs/a.json",
        "docs/missing.html", "docs/a.html", "DOCS/A.HTML", "link.html", "dir.html", "docs/a.HTML")]},
    {"title": "T", "built_from": "a", "models": [{"file": "m.glb", "index": "m.json"},
                                                 {"file": "m.json"}, {"file": "m.glb", "index": "m.html"}]},
    {"title": "T", "built_from": "a", "renders": [{"file": "r.png"}, {"file": "r.webp"}]},
]


class TheViewersRules(unittest.TestCase):
    """faults() is jig's, line for line, over sound and broken made-up bundles."""

    def test_same_as_jig(self):
        for view in BAD_VIEWS + ["not json"]:
            with tempfile.TemporaryDirectory() as tmp:
                out = os.path.join(tmp, "b")
                os.makedirs(os.path.join(out, "docs"))
                os.makedirs(os.path.join(out, "dir.html"))
                for rel in ("docs/a.html", "docs/a.HTML", "m.glb", "m.json", "r.png"):
                    open(os.path.join(out, rel), "w").close()
                open(os.path.join(tmp, "secret.html"), "w").close()
                os.symlink(os.path.join(tmp, "secret.html"), os.path.join(out, "link.html"))
                if view == "not json":
                    with open(os.path.join(out, "view.json"), "w") as f:
                        f.write("{")
                else:
                    with open(os.path.join(out, "view.json"), "w") as f:
                        json.dump(view, f)
                mine, jigs = bundle.faults(out), jig_view.faults(out)
                self.assertEqual(mine, jigs, view)
                self.assertTrue(mine, view)

    def test_missing_folder(self):
        self.assertEqual(bundle.faults("/nonexistent/x"), jig_view.faults("/nonexistent/x"))
        self.assertEqual(len(bundle.faults("/nonexistent/x")), 1)


if __name__ == "__main__":
    unittest.main()
