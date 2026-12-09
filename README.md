# pack-view

A jig pack (framework, packs and products design D1, D5 and D6). It writes a project's view bundle for jig's one viewer: static pages, the models and renders, and `view.json`. It comes with the skill that says how and the tests that hold it.

- `python/view_pack/`:
  - `page`: `esc`, `slug`, `dim` (a value with its basis and source), `card` (a register row), `page` (a whole page of sections) and its `STYLE`; `shell` (a page around a body and a style of the caller's), `figure`, and `is_static` (no script, no stylesheet link, nothing fetched from a site);
  - `bundle`: `commit`, `dirty` and `require_clean` (the commit it is built from, and whether it is that commit's), `inside`, `require_outside` and `require_empty` (where it is written), `write_text` and `copy_file`, `new` and `write_view` (view.json), and `faults` (the viewer's own rules, as jig's `lib/view.py` states them).
- `bin/view-check`: the viewer's rules on a built bundle, from a shell.
- `skills/view-bundle/SKILL.md`: the rules, for the seats.
- `tests/`: run with `python3 -m unittest discover -s tests -t .`. Every test uses made-up text and made-up checkouts.
  - `tests/reference/` holds verbatim excerpts of the code the pack came from (code only; the commits are in `SOURCE_COMMIT`): camdi-lab's and camdi-creekside's `tools/build_view.py`, and jig's `lib/view.py`. Each pack function is held to its excerpt.

The pack holds no product's content. A product keeps what its pages say and which models and renders it ships.

Where it came from: camdi-lab's `tools/build_view.py` (the page writer, the commit and clean checks, the bundle's files) and camdi-creekside's (`shell`, `figure`, the static check, the empty-folder check).

A product pins it in `.jig/config.toml`:

```toml
[packs]
view = "v0.1.0"
```

Versions are tags `vX.Y.Z`. A tag is never moved.
