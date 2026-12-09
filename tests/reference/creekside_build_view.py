"""Verbatim excerpts of camdi-creekside tools/build_view.py (code only; the commit is in SOURCE_COMMIT).
STATIC_STYLE is the product's own and is set by the test; the page check is the regex its main() uses."""
import html
import re

STATIC_STYLE = ""
LIVE = re.compile(r'<(script|link)\b|src="https?:')

def shell(title, style, body):
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><title>%s</title><style>%s%s</style>'
            '</head><body>\n%s\n</body></html>\n') % (html.escape(title), style, STATIC_STYLE, body)


def figure(src, title, desc):
    cap = "<h3>%s</h3>" % html.escape(title)
    if desc:
        cap += "<p>%s</p>" % html.escape(desc)
    return '<figure><img src="%s" alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>' % (
        html.escape(src, quote=True), html.escape(title, quote=True), cap)
