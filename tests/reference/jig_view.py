"""Verbatim excerpts of jig lib/view.py (code only; the commit is in SOURCE_COMMIT)."""
import json
import os

CTYPES = {
    ".html": "text/html; charset=utf-8",
    ".md": "text/plain; charset=utf-8",      # plain text until the viewer renders markdown (design D3)
    ".3mf": "model/3mf",
    ".glb": "model/gltf-binary",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".pdf": "application/pdf",
    ".json": "application/json",             # a model's index only
}


LISTS = ("docs", "models", "renders")


VIEW_JSON = "view.json"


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
    """(where, rel, is_index) for every file the bundle names, where being e.g. models[0].file. Skips what is not
    a string name; faults() reports those."""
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
    """Why a relative name is refused, or None. Pure text: no filesystem."""
    if not rel:
        return "is empty"
    if rel.startswith("/") or os.path.isabs(rel) or "\\" in rel or "\0" in rel:
        return "is not a relative path"
    if any(p in ("", ".", "..") for p in rel.split("/")):
        return "holds an empty part, . or .."
    return None


def _contained(folder, rel):
    """The real path of folder/rel when it is a regular file inside the folder's real path, else None."""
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
