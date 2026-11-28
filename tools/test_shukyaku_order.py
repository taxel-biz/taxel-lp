"""/shukyaku/ の並びとボタン（設計書 08 §5-2）。  python -m unittest tools.test_shukyaku_order -v"""
import re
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

    # --- 紹介動画（11/28 Takeru「両方入れる・流れでベストな所に」）---
    def test_video_between_flow_and_diag(self):
        for s in (self.lp, self.seo):
            self.assertEqual(s.count("<video"), 1)
            v = s.index("<video")
            self.assertGreater(v, s.index("<h2>探して、比べて、相談するまで"))
            self.assertLess(v, s.index('id="diag"'))

    def test_video_loads_lazily_and_muted(self):
        for s in (self.lp, self.seo):
            tag = re.search(r"<video[^>]*>", s).group(0)
            for a in ('preload="none"', "playsinline", "muted", "controls", "poster=", "aria-label=", 'aria-describedby="v-desc v-text"'):
                self.assertIn(a, tag)

    def test_video_files_exist(self):
        for s, base in ((self.lp, ROOT / "lp" / "shukyaku"), (self.seo, ROOT)):
            tag = re.search(r"<video[^>]*>", s).group(0)
            for a in ("src", "poster"):
                url = re.search(r'%s="([^"]+)"' % a, tag).group(1)
                if s is self.seo:
                    self.assertTrue(url.startswith("/lp/shukyaku/img/"), url)
                    path = ROOT / url.lstrip("/")
                else:
                    path = base / url
                self.assertTrue(path.is_file(), path)

    def test_video_is_lp_cut(self):
        # 最後の場面（「このレポートをもとに…」）を切った LP 用の40秒版を使う
        for s in (self.lp, self.seo):
            tag = re.search(r"<video[^>]*>", s).group(0)
            self.assertIn("taxel_intro_lp40.mp4", tag)

    def test_video_text_alternative(self):
        for s in (self.lp, self.seo):
            v = s.index("<video")
            d = s.index('<details class="v-text" id="v-text">')
            self.assertGreater(d, v)
            self.assertLess(d, s.index('id="diag"'))
            self.assertIn("動画の内容を文字で読む", s)
            self.assertIn("集客の運用は、まるごと託せる。", s)

    def test_video_ga_events(self):
        for s in (self.lp, self.seo):
            self.assertIn("lp_video_play", s)
            self.assertNotIn("report_video", s)


if __name__ == "__main__":
    unittest.main()
