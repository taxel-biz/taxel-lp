"""tools/check_cta.py のテスト。  python -m unittest tools.test_check_cta -v"""
import unittest

from tools.check_cta import check_html

OK = ('<meta name="taxel:cta" content="shukyaku"><a href="/shukyaku/?from=column_x_top">a</a>'
      '<h2>見出し</h2><a href="/shukyaku/?from=column_x_bottom">b</a>'
      '<script src="/assets/js/track.js" defer></script>')


class CheckCta(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(check_html("column/x/index.html", OK), [])

    def test_affiliate_in_column(self):
        self.assertTrue(check_html("column/x/index.html", '<a href="https://px.a8.net/a">'))

    def test_moshimo_in_column(self):
        self.assertTrue(check_html("column/x/index.html", '<a href="https://af.moshimo.com/a">'))

    def test_affiliate_allowed_in_keiei(self):
        self.assertEqual(check_html("keiei/y/index.html", '<a href="https://px.a8.net/a">'), [])

    def test_lp_link_in_keiei(self):
        self.assertTrue(check_html("keiei/y/index.html", '<a href="/shukyaku/?from=z">'))

    def test_karte_link_in_keiei(self):
        self.assertTrue(check_html("keiei/y/index.html", '<a href="/karte/">'))

    def test_top_after_h2(self):
        bad = OK.replace('<a href="/shukyaku/?from=column_x_top">a</a><h2>見出し</h2>',
                         '<h2>見出し</h2><a href="/shukyaku/?from=column_x_top">a</a>')
        self.assertTrue(check_html("column/x/index.html", bad))

    def test_missing_bottom(self):
        self.assertTrue(check_html("column/x/index.html", OK.replace("_bottom", "_end")))

    def test_duplicate_top(self):
        dup = OK.replace("<h2>", '<a href="/shukyaku/?from=column_x_top">c</a><h2>', 1)
        self.assertTrue(check_html("column/x/index.html", dup))

    def test_wrong_route(self):
        self.assertTrue(check_html("column/x/index.html", OK.replace('content="shukyaku"', 'content="karte"')))

    def test_missing_track_js(self):
        self.assertTrue(check_html("column/x/index.html", OK.replace('<script src="/assets/js/track.js" defer></script>', "")))

    def test_inline_targets_rejected(self):
        self.assertTrue(check_html("column/x/index.html", OK + "<script>var TARGETS=[]</script>"))

    def test_undeclared_column_skips_r3(self):
        self.assertEqual(check_html("column/x/index.html", "<h2>a</h2>"), [])


if __name__ == "__main__":
    unittest.main()
