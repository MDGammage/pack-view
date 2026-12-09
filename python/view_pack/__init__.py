"""pack-view: write a project's view bundle for jig's one viewer.

- `page`: a static HTML page writer (escaped text, cards with a value's basis and source, figures).
- `bundle`: the commit a bundle is built from, the checks that it is that commit's, files written outside the
  checkout, view.json, and the viewer's own rules for a bundle (`faults`).

A product keeps its own content: what its pages say, which models and renders it ships. The pack holds no
product's data.
"""
