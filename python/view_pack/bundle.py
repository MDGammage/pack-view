"""A view bundle for jig's one viewer: a folder outside the checkout holding view.json and the files it names.

    view = bundle.new("Title", bundle.commit(root))
    bundle.write_text(os.path.join(out, "docs", "a.html"), text); view["docs"].append({...})
    bundle.write_view(out, view)
    assert bundle.faults(out) == []

- `commit(root, short=True)`: the checkout's commit; without one there is no bundle.
- `dirty(root, paths)` and `require_clean(root, paths)`: whether what the bundle reads, and its generator, have
  local edits. A product either refuses to build then, or marks built_from with "-dirty".
- `inside(path, folder)` and `require_outside(out, root)`: a bundle is written outside the checkout.
  `require_empty(out)`: the folder is new or empty.
- `write_text`, `copy_file`: a file of the bundle, its folders made; text is UTF-8 with "\n" line ends.
- `new`, `write_view`: view.json, keys in the viewer's order, indented 2, UTF-8, with a closing newline.
- `faults(folder)`: the viewer's own rules for a bundle, one line per fault, [] when sound. They are jig's
  (lib/view.py), restated so a product's tests can hold its bundle without a jig checkout; `jig check` on the
  host stays the authority.

Nothing comes from the clock or the machine, so two builds of one commit can be byte-identical.
"""
import json
import os
import shutil
import subprocess


class BundleError(Exception):
    pass


# ---- the commit it is built from ------------------------------------------------------------------------------

def commit(root, short=True):
    """The commit of the checkout at `root`, short by default. Raises BundleError when there is none."""
    args = ["git", "rev-parse"] + (["--short"] if short else []) + ["HEAD"]
    try:
        done = subprocess.run(args, cwd=root, capture_output=True, text=True)
    except OSError as e:
        raise BundleError("cannot run git to name the commit this bundle is built from: %s" % e)
    sha = done.stdout.strip()
    if done.returncode != 0 or not sha:
        raise BundleError("no commit to name in built_from: `%s` failed in %s: %s"
                          % (" ".join(args), root, done.stderr.strip() or "no output"))
    return sha


def _status(root, paths):
    done = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--"] + list(paths),
                          cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise BundleError("cannot read the state of the bundle's inputs in %s: %s" % (root, done.stderr.strip()))
    return done.stdout.rstrip()


def dirty(root, paths):
    """True when any of `paths` (relative to the checkout) has a local edit or an untracked file."""
    return bool(_status(root, paths))


def require_clean(root, paths):
    """Raise BundleError, listing them, when any of `paths` has a local edit: the bundle would not be its commit's."""
    changed = _status(root, paths)
    if changed:
        raise BundleError("%s has local changes, so the bundle would not be its commit's: commit or discard them "
                          "first:\n%s" % (", ".join(paths), changed))


# ---- where it is written --------------------------------------------------------------------------------------

def inside(path, folder):
    """True when `path` is `folder` or under it, by real paths."""
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)


def require_outside(out, root):
    if inside(out, root):
        raise BundleError("--out %s is inside the checkout %s: the bundle is written outside it" % (out, root))


def require_empty(out):
    if os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
        raise BundleError("--out %s exists and is not an empty folder" % out)


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def copy_file(src, dst):
    if not os.path.isfile(src):
        raise BundleError("%s is missing: the bundle copies it as committed" % src)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


# ---- view.json ------------------------------------------------------------------------------------------------

VIEW_JSON = "view.json"
LISTS = ("docs", "models", "renders")


def new(title, built_from):
    """An empty view: add {"title", "file"} to docs and renders, {"key", "title", "file", "index"} to models."""
    return {"title": title, "built_from": built_from, "docs": [], "models": [], "renders": []}


def write_view(out, view):
    write_text(os.path.join(out, VIEW_JSON), json.dumps(view, indent=2, ensure_ascii=False) + "\n")


# ---- the viewer's rules (jig lib/view.py) --------------------------------------------------------------------

CTYPES = {
    ".html": "text/html; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
    ".3mf": "model/3mf",
    ".glb": "model/gltf-binary",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".pdf": "application/pdf",
    ".json": "application/json",             # a model's index only
}


def read(folder):
    """The parsed view.json of a folder. Raises ValueError, naming why, when it is missing or malformed."""
    path = os.path.join(folder, VIEW_JSON)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError as e:
        raise ValueError("%s unreadable: %s" % (VIEW_JSON, e.strerror or e))
    except ValueError as e:
        raise ValueError("%s is not valid JSON: %s" % (VIEW_JSON, e))
    if not isinstance(data, dict):
        raise ValueError("%s must be a JSON object" % VIEW_JSON)
    return data


def _entries(bundle):
    for kind in LISTS:
        items = bundle.get(kind)
        if not isinstance(items, list):
            continue
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            for key in ("file", "index") if kind == "models" else ("file",):
                if isinstance(item.get(key), str):
                    yield "%s[%d].%s" % (kind, i, key), item[key], key == "index"


def _bad_name(rel):
    if not rel:
        return "is empty"
    if rel.startswith("/") or os.path.isabs(rel) or "\\" in rel or "\0" in rel:
        return "is not a relative path"
    if any(p in ("", ".", "..") for p in rel.split("/")):
        return "holds an empty part, . or .."
    return None


def _contained(folder, rel):
    root = os.path.realpath(folder)
    real = os.path.realpath(os.path.join(root, rel))
    if not real.startswith(root.rstrip(os.sep) + os.sep) or not os.path.isfile(real):
        return None
    return real


def _ext_ok(rel, is_index):
    ext = os.path.splitext(rel)[1].lower()
    if ext not in CTYPES:
        return False
    return ext != ".json" or is_index


def faults(folder):
    """The faults of the bundle in folder, one line each. A fault names the entry (docs[0].file) and its value."""
    try:
        bundle = read(folder)
    except ValueError as e:
        return [str(e)]
    out = []
    for key in ("title", "built_from"):
        if not isinstance(bundle.get(key), str) or not bundle[key].strip():
            out.append("%s: %s must be a non-empty string" % (VIEW_JSON, key))
    for kind in LISTS:
        if kind not in bundle:
            continue
        items = bundle[kind]
        if not isinstance(items, list):
            out.append("%s: %s must be a list" % (VIEW_JSON, kind))
            continue
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                out.append("%s: %s[%d] must be an object" % (VIEW_JSON, kind, i))
            elif not isinstance(item.get("file"), str):
                out.append("%s: %s[%d].file must be a string" % (VIEW_JSON, kind, i))
            elif "index" in item and not isinstance(item["index"], str):
                out.append("%s: %s[%d].index must be a string" % (VIEW_JSON, kind, i))
    for where, rel, is_index in _entries(bundle):
        why = _bad_name(rel)
        if why is None and not _ext_ok(rel, is_index):
            why = "has an extension that is not allowed"
        if why is None and _contained(folder, rel) is None:
            why = "is not a file inside the folder"
        if why:
            out.append("%s: %s %s %s" % (VIEW_JSON, where, json.dumps(rel), why))
    return out
