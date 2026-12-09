"""view_pack.page writes exactly what the two products' own writers wrote, on made-up text."""
import random
import unittest

from tests import _paths  # noqa: F401
from view_pack import page
import creekside_build_view as ck
import lab_build_view as lab

HOSTILE = '<script>alert(1)</script> "q" & \'s\' <img src=x onerror=alert(2)>'
WORDS = ["Bench", "1.224A", "12 ft 6 in", "estimated", "spec", "measured", "photo IMG_0001.jpg", "", HOSTILE,
         "café °C", "a/b c"]


def text(rng):
    return " ".join(rng.choice(WORDS) for _ in range(rng.randint(0, 3)))


class SameAsTheProducts(unittest.TestCase):
    def test_lab_writer(self):
        rng = random.Random(7)
        self.assertEqual(page.STYLE, lab.STYLE)
        for _ in range(300):
            a, b, c = text(rng), text(rng), text(rng)
            self.assertEqual(page.esc(a), lab.esc(a))
            self.assertEqual(page.slug(a), lab.slug(a))
            self.assertEqual(page.dim(a, b, c), lab.dim(a, b, c))
            lines = [(text(rng), page.dim(text(rng), text(rng), text(rng))) for _ in range(rng.randint(0, 4))]
            self.assertEqual(page.card(a, b, c, lines), lab.card(a, b, c, lines))
            sections = [(text(rng), page.slug(text(rng)), rng.choice(["", page.card("x", "1", a, lines)]))
                        for _ in range(rng.randint(0, 4))]
            self.assertEqual(page.page(a, b, sections), lab.page(a, b, sections))

    def test_creekside_writer(self):
        rng = random.Random(11)
        ck.STATIC_STYLE = ".slides{margin:0}\n"
        for _ in range(300):
            a, b, c = text(rng), text(rng), text(rng)
            self.assertEqual(page.shell(a, b + ck.STATIC_STYLE, c), ck.shell(a, b, c))
            self.assertEqual(page.figure(a, b, c), ck.figure(a, b, c))
            self.assertEqual(page.is_static(a + c), ck.LIVE.search(a + c) is None)


class Behaviour(unittest.TestCase):
    def test_escapes_everything_it_is_given(self):
        out = page.page(HOSTILE, HOSTILE, [(HOSTILE, HOSTILE, "")])
        self.assertNotIn("<script>", out)
        self.assertNotIn("<img", out)
        self.assertTrue(page.is_static(out))
        self.assertTrue(page.is_static(page.figure("renders/a.png", HOSTILE, HOSTILE)))

    def test_one_section_has_no_list_and_an_empty_one_says_none(self):
        one = page.page("T", "L", [("S", "s", "")])
        self.assertNotIn("<nav>", one)
        self.assertIn('<p class="none">None.</p>', one)
        self.assertIn("<nav>", page.page("T", "L", [("S", "s", "x"), ("U", "u", "y")]))

    def test_a_caller_style(self):
        self.assertIn("<style>h1{}</style>", page.page("T", "L", [], style="h1{}"))
        self.assertNotIn("<p>", page.figure("a.png", "T", ""))

    def test_is_static(self):
        for live in ('<script src="x.js"></script>', '<link rel="stylesheet" href="x">',
                     '<img src="https://example.org/a.png">', '<img src="http://example.org/a.png">'):
            self.assertFalse(page.is_static(live), live)
        self.assertTrue(page.is_static('<img src="../renders/a.png"><a href="https://example.org">x</a>'))


if __name__ == "__main__":
    unittest.main()
