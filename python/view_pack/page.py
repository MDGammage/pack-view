"""A static page writer for a view bundle: one HTML file per page, its style inline, no script, nothing fetched.

jig's viewer opens a page in a sandbox with no script, so a page here is plain HTML and CSS.

- `esc` escapes any text; `slug` makes an id. Every function that takes text escapes it, except where a
  docstring says the argument is html already.
- `dim` shows a value with its basis (measured, spec, estimated...) and its source; `card` is one row of a
  register as a labelled list; `page` is a whole page of sections, with a list of them when there is more than
  one. `STYLE` is their stylesheet, light and dark.
- `shell` wraps a body in a page with a style of the caller's; `figure` is an image with its title and caption.
- `is_static` says whether a page would still run a script or fetch from another site.
"""
import html
import re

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


def esc(text):
    return html.escape(str(text), quote=True)


def slug(text):
    """An id for a section: letters, digits, '.', '-' and '_' kept, anything else '-'."""
    return "".join(c if c.isalnum() or c in ".-_" else "-" for c in str(text))


def dim(value, basis, source):
    """A value with its unit as the product holds it, its basis and its source. All escaped."""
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


def page(title, lead, sections, style=STYLE):
    """A whole page. `sections` is [(heading, anchor, html)]; with more than one, a list of them leads the page.
    A section with no html says None."""
    out = ['<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
           "<title>%s</title>\n<style>%s</style></head>\n<body><main>\n<h1>%s</h1>\n<p class=\"lead\">%s</p>\n"
           % (esc(title), style, esc(title), esc(lead))]
    if len(sections) > 1:
        out.append("<nav>%s</nav>\n" % "".join('<a href="#%s">%s</a>' % (esc(a), esc(h)) for h, a, _ in sections))
    for heading, anchor, body in sections:
        out.append('<h2 id="%s">%s</h2>\n%s' % (esc(anchor), esc(heading), body or '<p class="none">None.</p>\n'))
    out.append("</main></body></html>\n")
    return "".join(out)


def shell(title, style, body):
    """A page around `body` (html already) with the caller's `style` inline."""
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><title>%s</title><style>%s</style>'
            '</head><body>\n%s\n</body></html>\n') % (html.escape(title), style, body)


def figure(src, title, desc):
    """An image with its title and, when there is one, its caption. All escaped."""
    cap = "<h3>%s</h3>" % html.escape(title)
    if desc:
        cap += "<p>%s</p>" % html.escape(desc)
    return '<figure><img src="%s" alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>' % (
        html.escape(src, quote=True), html.escape(title, quote=True), cap)


_LIVE = re.compile(r'<(script|link)\b|src="https?:')


def is_static(text):
    """False when a page would still run a script, link a stylesheet or font, or fetch an image from a site."""
    return _LIVE.search(text) is None
