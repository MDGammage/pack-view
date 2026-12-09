---
name: view-bundle
description: How to write a project's view bundle for jig's one viewer with pack-view (static pages, models, renders, view.json). Use when a product that pins pack-view adds or changes tools/build_view.py, a page of its bundle, or the bundle's tests.
---

# A view bundle, with pack-view

The pack holds the writer and the rules. The product holds what its pages say and which models and renders
it ships.

## Rules

- **One generator, `tools/build_view.py --out <folder>`.** It only reads the checkout and writes outside it
  (`bundle.require_outside`). It runs no other generator: models and renders are copied as committed.
- **Name the commit.** `built_from` is `bundle.commit(root)`. Either refuse a build with local edits to what the
  bundle reads and to the generator (`bundle.require_clean(root, paths)`), or mark it
  `commit + "-dirty"` (`bundle.dirty`). Pick one and say which in the generator's docstring.
- **Static pages.** The viewer opens a page with no script. Write pages with `page.page` or `page.shell`;
  check each with `page.is_static` before writing it. No web fonts, no CDN, no image from another site: an
  image is a file in the bundle or a `data:` URI.
- **Escape everything.** `page.esc` any text the product did not write as HTML itself. `dim` and `card` escape
  for you; a card's line values are html, so build them with `dim` or `esc`.
- **Show a value as the product holds it.** `page.dim(value, basis, source)`: its unit in the value, its basis
  (measured, spec, estimated) and its source. Never convert, round or fill one in on a page.
- **Byte-identical builds.** Nothing from the clock, the machine, a random number or a dict's chance order.
  Two builds of one commit give the same files: test that.
- **Hold it to the viewer.** The product's tests build a bundle and assert `bundle.faults(out) == []`.
  `jig check` on the host stays the authority.

## Commands

```
view-check FOLDER    the viewer's rules on a built bundle; exit 1 with one line per fault
```
