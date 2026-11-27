"""/shukyaku/ の並びとボタン（設計書 08 §5-2）。  python -m unittest tools.test_shukyaku_order -v"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ShukyakuOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lp = (ROOT / "lp" / "shukyaku" / "index.html").read_text(encoding="utf-8")
        cls.seo = (ROOT / "shukyaku" / "index.html").read_text(encoding="utf-8")

    def test_diag_after_flow(self):
        for s in (self.lp, self.seo):
            self.assertGreater(s.index('id="diag"'), s.index("<h2>探して、比べて、相談するまで"))

    def test_one_cta_pair_after_price(self):
        for s in (self.lp, self.seo):
            self.assertEqual(s.count('class="cta-pair"'), 1)
            self.assertIn('data-pos="price"', s)
            self.assertGreater(s.index('class="cta-pair"'), s.index('id="price"'))

    def test_karte_price_line(self):
        for s in (self.lp, self.seo):
            self.assertIn("顧客カルテの料金", s)

    def test_seo_has_one_h1(self):
        self.assertEqual(self.seo.count("<h1"), 1)

    def test_lp_keeps_five_fv(self):
        for k in "oabcn":
            self.assertEqual(self.lp.count('data-fv="%s"' % k), 1)

    def test_ga_sends_from(self):
        # lp.js が ?from= を読み、GA の2つの送信口（ga と goAfterGa）の両方に載せる
        self.assertIn('get("from")', self.lp)
        self.assertEqual(self.lp.count("{variant: cur, from: FROM"), 2)


if __name__ == "__main__":
    unittest.main()
