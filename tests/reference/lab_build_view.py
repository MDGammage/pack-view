"""Verbatim excerpts of camdi-lab tools/build_view.py (code only; the commit is in SOURCE_COMMIT)."""
import html
import subprocess
import os

STYLE = """
*{box-sizing:border-box}
body{margin:0;padding:12px;font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1a1a1a;
background:#f4f4f1;overflow-wrap:anywhere}
main{max-width:720px;margin:0 auto}
h1{font-size:1.35rem;margin:0 0 4px}
h2{font-size:1.15rem;margin:24px 0 8px;padding-top:8px;border-top:2px solid #bf5700}
h3{font-size:1rem;margin:0 0 6px}
p.lead{margin:0 0 12px;color:#555;font-size:.9rem}
nav{margin:8px 0 4px;display:flex;flex-wrap:wrap;gap:6px}
nav a{display:inline-block;padding:6px 10px;border:1px solid #bbb;border-radius:14px;background:#fff;
color:#1a1a1a;text-decoration:none;font-size:.9rem}
.card{background:#fff;border:1px solid #d8d8d3;border-radius:8px;padding:10px 12px;margin:0 0 10px}
.card .n{color:#bf5700;font-weight:700}
dl{margin:0}
dt{font-size:.75rem;text-transform:uppercase;letter-spacing:.04em;color:#666;margin-top:6px}
dd{margin:0}
.b{display:inline-block;padding:0 6px;border-radius:4px;font-size:.8rem;border:1px solid #999;background:#eee}
.b.estimated{background:#fff3d6;border-color:#c9952a}
.b.spec,.b.measured{background:#e0f1e0;border-color:#4c8a4c}
.src{display:block;color:#555;font-size:.85rem}
.tbd{font-weight:700;color:#9a2a00}
p.none{color:#666;font-style:italic;margin:0 0 10px}
@media (prefers-color-scheme:dark){
body{background:#161616;color:#e8e8e8}
.card,nav a{background:#222;border-color:#444;color:#e8e8e8}
p.lead,.src,dt,p.none{color:#aaa}
.b{background:#333;border-color:#777}
.b.estimated{background:#4a3a10;border-color:#c9952a}
.b.spec,.b.measured{background:#1f3d1f;border-color:#4c8a4c}
.tbd{color:#ff9a6b}
}
"""


class BuildError(Exception):
    pass


def esc(text):
    return html.escape(str(text), quote=True)


def slug(text):
    """An id for a section: letters, digits, '.', '-' and '_' kept, anything else '-'."""
    return "".join(c if c.isalnum() or c in ".-_" else "-" for c in str(text))


def dim(value, basis, source):
    """A dimension as the register holds it: the value with its unit, its basis, its source. All escaped."""
    out = esc(value)
    if basis:
        out += ' <span class="b %s">%s</span>' % (slug(basis), esc(basis))
    if source:
        out += ' <span class="src">%s</span>' % esc(source)
    return out


def card(ident, number, title, lines):
    """One register row. `lines` is [(label, html)]: the html is already escaped; number and title are not."""
    body = "".join("<dt>%s</dt><dd>%s</dd>" % (esc(label), value) for label, value in lines)
    return ('<section class="card" id="%s"><h3><span class="n">%s</span> %s</h3><dl>%s</dl></section>\n'
            % (esc(ident), esc(number), esc(title), body))


def page(title, lead, sections):
    """A whole page. `sections` is [(heading, anchor, html)]; with more than one, a list of them leads the page."""
    out = ['<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
           "<title>%s</title>\n<style>%s</style></head>\n<body><main>\n<h1>%s</h1>\n<p class=\"lead\">%s</p>\n"
           % (esc(title), STYLE, esc(title), esc(lead))]
    if len(sections) > 1:
        out.append("<nav>%s</nav>\n" % "".join('<a href="#%s">%s</a>' % (esc(a), esc(h)) for h, a, _ in sections))
    for heading, anchor, body in sections:
        out.append('<h2 id="%s">%s</h2>\n%s' % (esc(anchor), esc(heading), body or '<p class="none">None.</p>\n'))
    out.append("</main></body></html>\n")
    return "".join(out)


def built_from(root):
    """The short commit of the checkout at `root`. Without one there is no bundle (design D5)."""
    try:
        done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True)
    except OSError as e:
        raise BuildError("cannot run git to name the commit this bundle is built from: %s" % e)
    commit = done.stdout.strip()
    if done.returncode != 0 or not commit:
        raise BuildError("no commit to name in built_from: `git rev-parse --short HEAD` failed in %s: %s"
                         % (root, done.stderr.strip() or "no output"))
    return commit


def require_clean(root):
    """The bundle names a commit, so what it holds must be that commit's: no local edit to what it reads or to the generator that reads it."""
    done = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "register", "model",
                           "tools/build_view.py"],
                          cwd=root, capture_output=True, text=True)
    if done.returncode != 0:
        raise BuildError("cannot read the state of the bundle's inputs in %s: %s" % (root, done.stderr.strip()))
    if done.stdout.strip():
        raise BuildError("register/, model/ or tools/build_view.py has local changes, so the bundle would not be its commit's: commit "
                         "or discard them first:\n%s" % done.stdout.rstrip())


def _inside(path, folder):
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)
