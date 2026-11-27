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

    # --- Codex 指摘（2026-11-28 code_qa）：書き方の違いですり抜けない ---
    def test_protocol_relative_affiliate(self):
        self.assertTrue(check_html("column/x/index.html", '<a href="//px.a8.net/a">'))

    def test_single_quoted_lp_link_in_keiei(self):
        self.assertTrue(check_html("keiei/y/index.html", "<a href='/karte/'>"))

    def test_absolute_lp_link_in_keiei(self):
        self.assertTrue(check_html("keiei/y/index.html", '<a href="https://www.taxel.biz/shukyaku/">'))

    def test_meta_attribute_order(self):
        swapped = OK.replace('<meta name="taxel:cta" content="shukyaku">', '<meta content="shukyaku" name="taxel:cta">')
        self.assertEqual(check_html("column/x/index.html", swapped), [])
        self.assertTrue(check_html("column/x/index.html", swapped.replace("_bottom", "_end")))

    def test_commented_out_cta_does_not_count(self):
        hidden = ('<meta name="taxel:cta" content="shukyaku"><!-- <a href="/shukyaku/?from=column_x_top">a</a> -->'
                  '<h2>見出し</h2><!-- <a href="/shukyaku/?from=column_x_bottom">b</a> '
                  '<script src="/assets/js/track.js" defer></script> -->')
        self.assertTrue(check_html("column/x/index.html", hidden))

    def test_protocol_relative_lp_link_in_keiei(self):
        self.assertTrue(check_html("keiei/y/index.html", '<a href="//www.taxel.biz/karte/">'))

    def test_affiliate_name_in_other_path_is_not_affiliate(self):
        self.assertEqual(check_html("column/x/index.html", '<a href="//example.com/a8.net-guide">'), [])

    def test_undeclared_column_skips_r3(self):
        self.assertEqual(check_html("column/x/index.html", "<h2>a</h2>"), [])


if __name__ == "__main__":
    unittest.main()
