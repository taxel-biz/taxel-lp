# -*- coding: utf-8 -*-
"""4段目（設計 08 §5-5）：/keiei/ のアフィリ記事9本の料金を 2026-11-30 に公式ページで照合した結果。
  python -m unittest tools.test_stage4
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
K = ROOT / "keiei"

# 製品の料金を並べて選ばせる記事：冒頭の早見表＋詳しい表の2回・取り上げた基準
COMPARE = ["cloud-kaikei-hikaku", "kaikei-soft-kojin", "kyuyo-keisan-soft-hikaku", "seikyusho-soft-osusume"]
# 解説型：比較表2回は当てはめない（料金があれば税区分と確認日だけ）
EXPLAIN = ["denshichobo-soft", "kaikei-soft-houjin", "kaikei-soft-muryo", "kaikei-soft-norikae", "yayoi-kaikei-online"]
PRICED = ["cloud-kaikei-hikaku", "kaikei-soft-houjin", "kaikei-soft-kojin", "kaikei-soft-muryo",
          "kyuyo-keisan-soft-hikaku", "seikyusho-soft-osusume", "yayoi-kaikei-online"]


def read(slug):
    return (K / slug / "index.html").read_bytes().decode("utf-8")


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def summary_block(s):
    i = s.index("取り上げた基準")
    j = s.index("</table>", i)
    return s[i:j]


class Compare(unittest.TestCase):
    def test_summary_and_detail_tables(self):
        for slug in COMPARE:
            s = read(slug)
            with self.subTest(slug=slug):
                self.assertEqual(s.count("取り上げた基準"), 1)
                self.assertIn("順位は付けていません", s)
                self.assertGreaterEqual(s.count("<table"), 2)
                # 早見表は冒頭：早見表より前に表は無く、早見表の後ろに詳しい料金の表がある
                art = s[s.index("<article"):]
                k = art.index("<strong>取り上げた基準</strong>")
                self.assertNotIn("<table", art[:k])
                after = art[art.index("</table>", k):]
                self.assertIsNotNone(re.search(r"<table[^>]*>.*?[0-9,]+円", after, re.S))

    def test_summary_prices_match_detail(self):
        # 早見表の金額は、早見表の外（詳しい表・本文）にも同じ値で出てくる＝書き写しのズレがない
        for slug in COMPARE:
            s = read(slug)
            blk = summary_block(s)
            rest = s.replace(blk, "")
            for amt in set(re.findall(r"[0-9][0-9,]*円", text(blk))):
                if slug == "kyuyo-keisan-soft-hikaku" and amt in ("4,000円", "7,980円"):
                    pass  # 人数別の表と同じ値（下で確かめる）
                with self.subTest(slug=slug, amt=amt):
                    self.assertIn(amt, text(rest))

    def test_summary_states_tax(self):
        for slug in COMPARE:
            blk = text(summary_block(read(slug)))
            with self.subTest(slug=slug):
                self.assertTrue("税抜" in blk or "表記なし" in blk)


class Prices(unittest.TestCase):
    def test_checked_date(self):
        for slug in PRICED:
            with self.subTest(slug=slug):
                self.assertRegex(text(read(slug)), r"(2026年)?11月30日[^。]*(確認|再確認)|2026-11-30 に再確認")

    def test_old_values_gone(self):
        bad = {
            "kaikei-soft-kojin": ["月払いは月2,380円", "税込・税抜の表記を読み取れなかった", "2026年11月11日時点"],
            "seikyusho-soft-osusume": ["最大1,000枚", "税込・税抜の表記はページ上で確認できなかった"],
            "kyuyo-keisan-soft-hikaku": ["「/人」に変わっていた", "オプション料金なし", "11月2日に再確認"],
            "yayoi-kaikei-online": ["現時点では予定していない", "サービス終了の予定は現時点でない"],
            "cloud-kaikei-hikaku": ["今回は確認していません", "2026年10月13日確認", "2026年9月29日確認"],
        }
        for slug, words in bad.items():
            s = text(read(slug))
            for w in words:
                with self.subTest(slug=slug, w=w):
                    self.assertNotIn(w, s)

    def test_new_values(self):
        self.assertIn("月払いは月2,980円", read("kaikei-soft-kojin"))
        self.assertIn("1通70円（税抜）", read("seikyusho-soft-osusume"))
        self.assertIn("終了日は発表されていない", read("yayoi-kaikei-online"))
        
    def test_kyuyo_ten_people(self):
        # 早見表の10名の月額 = 人数別の表の10名の行
        s = read("kyuyo-keisan-soft-hikaku")
        row = re.search(r"<tr><td>10名</td>(.*?)</tr>", s).group(1)
        cells = re.findall(r"<td>([^<]*)</td>", row)
        self.assertEqual(cells[0], "4,000円")  # ジョブカン
        self.assertEqual(cells[1], "4,000円")  # freee ミニマム
        self.assertEqual(cells[3], "7,980円")  # マネフォ ビジネス
        blk = summary_block(s)
        self.assertEqual(re.findall(r"<td>([0-9,]+円)</td>", blk), ["4,000円", "4,000円", "7,980円"])


class Codex1(unittest.TestCase):
    def test_kyuyo_tax_unknown_is_said(self):
        s = read("kyuyo-keisan-soft-hikaku")
        blk = summary_block(s)
        self.assertIn("5名で2,000円（税区分の表記なし）", blk)
        self.assertIn("税区分の表記がない5名分と税抜の追加分を足したもの", s)
        h = re.search(r"<h2>人数別の月額（([^<]*)）</h2>", s).group(1)
        self.assertNotIn("税抜", h)
        self.assertIn("税区分の表記なし", h)

    def test_revision_dates(self):
        # 法人向けの MF のページは「2027年6月」。個人向け（確定申告）は記事の既存の記載
        for slug in ["cloud-kaikei-hikaku", "kaikei-soft-houjin", "kyuyo-keisan-soft-hikaku", "seikyusho-soft-osusume"]:
            s = text(read(slug))
            with self.subTest(slug=slug):
                self.assertIn("2027年6月", s)
                self.assertNotIn("2026年12月に料金", s)

    def test_unverified_is_said(self):
        self.assertIn("<td>ひとり法人</td><td>2,980円</td><td>未確認</td>", read("cloud-kaikei-hikaku"))

    def test_yayoi_no_inference(self):
        s = text(read("yayoi-kaikei-online"))
        self.assertNotIn("急ぐ理由", s)
        self.assertIn("終了日は発表されていません", s)


class OfficialLinks(unittest.TestCase):
    # 料金を並べる4本：各製品の料金の下に公式ページへのリンク。弥生だけボタンにしない
    EXPECT = {
        "cloud-kaikei-hikaku": ["biz.moneyforward.com/accounting/price/", "www.freee.co.jp/accounting/small-medium/pricing/", "a8mat=4BGBN2+EUNA0I+35XE+6IP2Q"],
        "seikyusho-soft-osusume": ["a8mat=4BGBN3+BCFDRM+2ZJ4+69WPU", "www.freee.co.jp/invoice/pricing/", "biz.moneyforward.com/invoice/price/"],
        "kaikei-soft-kojin": ["a8mat=4BGBN2+EUNA0I+35XE+5YJRM", "www.freee.co.jp/personal-business/accounting/pricing/", "biz.moneyforward.com/tax_return/price/"],
        "kyuyo-keisan-soft-hikaku": ["payroll.jobcan.ne.jp/plan/", "www.freee.co.jp/hr/pricing/", "biz.moneyforward.com/payroll/price/"],
    }
    OFFICIAL = ("https://biz.moneyforward.com/", "https://www.freee.co.jp/", "https://payroll.jobcan.ne.jp/", "https://px.a8.net/svt/ejp?a8mat=")

    def lines(self, s):
        return re.findall(r'<p class="text-\[13\.5px\]">公式ページ：(.*?)</p>', s)

    def test_one_link_per_product_in_order(self):
        for slug, want in self.EXPECT.items():
            s = read(slug)
            hrefs = [h for ln in self.lines(s) for h in re.findall(r'href="([^"]+)"', ln)]
            with self.subTest(slug=slug):
                self.assertEqual(len(hrefs), 3)
                for h, w in zip(hrefs, want):
                    self.assertIn(w, h)
                    self.assertTrue(h.startswith(self.OFFICIAL), h)

    def test_affiliate_marked(self):
        for slug in self.EXPECT:
            for ln in self.lines(read(slug)):
                for a in re.findall(r"<a [^>]*>[^<]*</a>[^<／]*", ln):
                    with self.subTest(slug=slug, a=a[:60]):
                        if "a8.net" in a:
                            self.assertIn('rel="sponsored nofollow"', a)
                            self.assertIn("（PR）", a)
                        else:
                            self.assertNotIn("sponsored", a)
                            self.assertNotIn("（PR）", a)

    def test_links_sit_after_price_tables(self):
        # 公式ページの行は、早見表より後ろ（詳しい料金の側）にある
        for slug in self.EXPECT:
            s = read(slug)
            with self.subTest(slug=slug):
                self.assertLess(s.index("<strong>取り上げた基準</strong>"), s.index('<p class="text-[13.5px]">公式ページ：'))

    def test_each_link_right_under_its_price_table(self):
        # 各リンク行は、対応する製品の料金表の後ろで、次の製品の見出し（または次の h2）より前にある
        SECTIONS = {
            "cloud-kaikei-hikaku": [("<h3>マネーフォワード クラウド会計（", "accounting/price/"),
                                    ("<h3>freee会計（", "small-medium/pricing/"),
                                    ("<h3>弥生会計 Next（", "35XE+6IP2Q")],
            "seikyusho-soft-osusume": [("<h3>Misoca（弥生）</h3>", "69WPU"),
                                       ("<h3>freee請求書</h3>", "invoice/pricing/"),
                                       ("<h3>マネーフォワード クラウド請求書（法人向け）</h3>", "invoice/price/")],
            # この2本は3製品が1つの料金表にまとまっている：表の下の1行に3製品すべてのリンク
            "kaikei-soft-kojin": [("<h2>個人事業主向け会計ソフト3社の料金",
                                   ["35XE+5YJRM", "personal-business/accounting/pricing/", "tax_return/price/"])],
            "kyuyo-keisan-soft-hikaku": [("<h2>3製品の料金（",
                                          ["jobcan.ne.jp/plan/", "hr/pricing/", "payroll/price/"])],
        }
        for slug, secs in SECTIONS.items():
            s = read(slug)
            for head, key in secs:
                start = s.index(head)
                table_end = s.index("</table>", start)
                nxt = min(x for x in (s.find("<h3", start + 1), s.find("<h2", start + 1)) if x > 0)
                line = s.index('<p class="text-[13.5px]">公式ページ：<a href="', table_end)
                with self.subTest(slug=slug, head=head):
                    self.assertLess(table_end, nxt)
                    self.assertLess(line, nxt)
                    body = s[line: s.index("</p>", line)]
                    if isinstance(key, list):
                        self.assertEqual([k for k in key if k in body], key)
                        self.assertEqual(len(self.lines(s)), 1)
                    else:
                        self.assertIn(key, body.split("</a>")[0])

    def test_every_a8_link_on_page_is_sponsored(self):
        for slug in COMPARE + EXPLAIN:
            for a in re.findall(r"<a [^>]*a8\.net[^>]*>", read(slug)):
                with self.subTest(slug=slug):
                    self.assertIn("sponsored", a)


class Rules(unittest.TestCase):
    def test_pr_and_no_lp_links(self):
        for slug in COMPARE + EXPLAIN:
            s = read(slug)
            art = s[s.index("<article"): s.index("</article>")]
            with self.subTest(slug=slug):
                self.assertRegex(text(art[:4000]), r"PR|広告|アフィリエイト")
                self.assertIsNone(re.search(r'href="/(karte|shukyaku)/', art))

    def test_explain_not_forced_into_ranking(self):
        for slug in EXPLAIN:
            with self.subTest(slug=slug):
                self.assertNotIn("取り上げた基準", read(slug))


if __name__ == "__main__":
    unittest.main()
