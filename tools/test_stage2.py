"""2段目：/karte/ 新設とトップの差し替え（設計書 08 §5-0・5-1・5-3）。  python -m unittest tools.test_stage2 -v"""
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parents[1]
# 引用符の種類・前後の空白・絶対URL（プロトコル省略も）を問わない
OLD_ANCHORS = re.compile(r"""href\s*=\s*["']?(?:(?:https?:)?//(?:www\.)?taxel\.biz)?/(?:\?[^"'#\s>]*)?#(flow|features|pricing|security|faq|voice|demo|solutions|all-features)(?=["'\s>])""", re.I)
LP_LINK = re.compile(r"""href\s*=\s*["']?(?:(?:https?:)?//(?:www\.)?taxel\.biz)?/(karte|shukyaku)(?:[/"'?#\s>]|$)""", re.I)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def before_first_h2(s):
    return s[: s.index("<h2")]


class Karte(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = read("karte/index.html")

    def test_canonical(self):
        self.assertIn('<link rel="canonical" href="https://www.taxel.biz/karte/">', self.s)
        self.assertIn('<meta property="og:url" content="https://www.taxel.biz/karte/">', self.s)
        self.assertEqual(self.s.count("<h1"), 1)
        self.assertNotIn('"@type": "WebSite"', self.s)

    def test_fv_two_buttons(self):
        fv = before_first_h2(self.s)
        self.assertIn("税理士事務所専用", fv)
        self.assertIn('href="/yoyaku/?from=karte_fv"', fv)
        self.assertIn('href="/download/?from=karte_fv"', fv)
        self.assertNotIn("/trial/", self.s)
        for w in ("作業が楽になる", "顧問先と話す時間が増える", "顧問料"):
            self.assertIn(w, fv)

    def test_no_accounting_integration(self):
        for w in ("freee", "マネーフォワード"):
            self.assertNotIn(w, self.s)

    def test_pricing_three_tiers(self):
        p = self.s[self.s.index('id="pricing"'): self.s.index('id="faq"')]
        for w in ("&yen;9,800", "&yen;19,800", "&yen;29,800", "15社", "40社", "60社", "61社", "初月0円", "おすすめ",
                  "LINE", "集客改善と一緒に使う場合"):
            self.assertIn(w, p)
        self.assertNotIn("エンタープライズ", p)
        self.assertNotIn("5つのプラン", self.s)

    def test_contact_form_and_last_buttons(self):
        c = self.s[self.s.index('id="contact"'):]
        self.assertIn('name="contact"', c)
        self.assertIn('href="/yoyaku/?from=karte_bottom"', c)
        self.assertIn('href="/download/?from=karte_bottom"', c)

    def test_common_nav(self):
        nav = re.search(r"<nav.*?</nav>", self.s, re.S).group(0)
        for href in ("/shukyaku/", "/karte/", "/taxel_column/", "/company/"):
            self.assertIn('href="%s"' % href, nav)
        self.assertIn('href="/#contact"', re.search(r"<header.*?</header>", self.s, re.S).group(0))

    def test_tracking(self):
        self.assertIn('<script src="/assets/js/track.js" defer></script>', self.s)
        self.assertNotIn("var TARGETS", self.s)
        self.assertIn("G-TMK64P44XG", self.s)

    def test_no_old_anchors(self):
        self.assertIsNone(OLD_ANCHORS.search(self.s))


class Top(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = read("index.html")

    def test_production_head(self):
        self.assertNotIn("<base", self.s)
        self.assertNotIn('name="robots" content="noindex"', self.s)
        self.assertNotIn("file:///", self.s)
        self.assertIn("gtag('config', 'G-TMK64P44XG')", self.s)
        self.assertIn('<link rel="canonical" href="https://www.taxel.biz/">', self.s)
        self.assertEqual(self.s.count("<h1"), 1)

    def test_cards_route_to_two_lps(self):
        self.assertEqual(self.s.count('href="/shukyaku/?from=top_card"'), 1)
        self.assertEqual(self.s.count('href="/karte/?from=top_card"'), 1)
        self.assertIn("新しい顧問先を増やしたい事務所へ", self.s)
        self.assertIn("顧問先のことを1か所で見て、提案につなげたい事務所へ", self.s)
        # 振り分けカードは FV のすぐ下（最初の h2 の節）
        self.assertLess(self.s.index("/shukyaku/?from=top_card"), self.s.index('id="founder"'))

    def test_no_signup_buttons_on_top(self):
        self.assertNotRegex(self.s, r"href=[\"']?/yoyaku/")  # リンクだけを見る（説明のコメントは除く）
        self.assertNotIn("/trial/", self.s)

    def test_specialist_label(self):
        self.assertIn("税理士事務所専用", before_first_h2(self.s))

    def test_flywheel_images_exist(self):
        for m in re.findall(r'(?:src|srcset)="(/assets/top/[^"]+)"', self.s):
            self.assertTrue((ROOT / m.lstrip("/")).is_file(), m)
        self.assertIn("/assets/top/", self.s)

    def test_contact_topics(self):
        c = self.s[self.s.index('id="contact"'):]
        for w in ("集客改善について", "顧客カルテについて", "その他"):
            self.assertIn(w, c)

    def test_legacy_redirect_to_karte(self):
        head = self.s[: self.s.index("</head>")]
        self.assertIn("/karte/", head)
        self.assertIn("'/lp/'", head)

    def test_tracking(self):
        self.assertIn('<script src="/assets/js/track.js" defer></script>', self.s)
        self.assertNotIn("var TARGETS", self.s)

    def test_no_old_anchors(self):
        self.assertIsNone(OLD_ANCHORS.search(self.s))


class CodexRound1(unittest.TestCase):
    """Codex 1回目（2026-11-29）の指摘"""

    def forms(self, rel):
        return re.findall(r"<form\b.*?</form>", read(rel), re.S)

    def test_forms_carry_from(self):
        for rel in ("index.html", "karte/index.html", "download/index.html"):
            for f in self.forms(rel):
                self.assertIn('name="from"', f, rel)
            self.assertIn("data-from-field", read(rel), rel)

    def test_top_topic_first_and_unselected(self):
        f = self.forms("index.html")[0]
        fields = re.findall(r'<(?:input|select|textarea)\b[^>]*\bname="([^"]+)"', f)
        visible = [n for n in fields if n not in ("form-name", "bot-field", "from", "entry_from")]
        self.assertEqual(visible[0], "ご相談内容")
        sel = re.search(r'<select\b[^>]*name="ご相談内容".*?</select>', f, re.S).group(0)
        self.assertIn("required", sel)
        self.assertRegex(sel, r'<option value="" selected disabled>')

    def test_reading_claim_is_limited(self):
        s = read("karte/index.html")
        self.assertNotIn("読み違いがあればその場で分かります", s)
        self.assertIn("合わない所", s)

    def test_no_contradicting_fee_claim(self):
        self.assertNotIn("追加料金のかかる機能はありません", read("karte/index.html"))

    def test_keiei_header_has_contact(self):
        for p in ROOT.glob("keiei/**/*.html"):
            h = re.search(r"<header.*?</header>", p.read_text(encoding="utf-8"), re.S).group(0)
            self.assertIn('href="/#contact"', h, p.as_posix())

    def test_empty_v_redirects(self):
        head = read("index.html")
        self.assertIn("has('v')", head[: head.index("</head>")])


class CodexRound2(unittest.TestCase):
    """Codex 2回目（2026-11-29）の指摘"""

    def keiei_pages(self):
        return sorted(ROOT.glob("keiei/**/*.html"))

    def test_keiei_contact_visible_on_phone(self):
        # nav.js がメニューをスマホ用の帯に写す。ヘッダーのメニューは lg 以上だけ（nav.js の帯と重ならない）
        for p in self.keiei_pages():
            s = p.read_text(encoding="utf-8")
            h = re.search(r"<header.*?</header>", s, re.S).group(0)
            self.assertIn('href="/#contact"', h, p.as_posix())
            self.assertIn('<script src="/assets/nav.js', s, p.as_posix())
            self.assertNotIn("md:flex", re.search(r"<nav\b[^>]*>", h).group(0), p.as_posix())

    def test_entry_from_is_kept_across_pages(self):
        for rel in ("index.html", "karte/index.html", "download/index.html"):
            s = read(rel)
            for f in re.findall(r"<form\b.*?</form>", s, re.S):
                self.assertIn('name="entry_from"', f, rel)
            self.assertIn("sessionStorage", s, rel)

    def test_karte_topic_unselected(self):
        s = read("karte/index.html")
        sel = re.search(r'<select\b[^>]*name="ご相談内容".*?</select>', s, re.S).group(0)
        self.assertRegex(sel, r'<option value="" selected disabled>')

    def test_all_features_claim_excludes_pending(self):
        s = read("karte/index.html")
        self.assertNotIn("ここに並ぶ機能は、どのプランでもすべて使えます", s)

    def test_old_anchor_with_query_is_detected(self):
        self.assertTrue(OLD_ANCHORS.search('<a href="/?from=x#pricing">'))
        self.assertTrue(OLD_ANCHORS.search("<a href='//www.taxel.biz/#faq'>"))
        self.assertFalse(OLD_ANCHORS.search('<a href="/#contact">'))
        self.assertTrue(LP_LINK.search("<a href='/karte/'>"))


class LinkParser(HTMLParser):
    """<a href> を拾う（文字参照は HTMLParser がほどく・コメントの中は数えない）"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self.hrefs.append(v.strip())


def resolved_links(path):
    """ページの URL から解決した、サイト内リンク（パス・アンカー）"""
    rel = path.relative_to(ROOT).as_posix()
    base = "https://www.taxel.biz/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)
    lp = LinkParser()
    lp.feed(path.read_text(encoding="utf-8"))
    out = []
    for h in lp.hrefs:
        u = urlparse(urljoin(base, h))
        if u.scheme in ("http", "https") and u.netloc in ("www.taxel.biz", "taxel.biz"):
            path = u.path[: -len("index.html")] if u.path.endswith("/index.html") else u.path  # 公開URLと同じに（/index.html → /）
            out.append((path, u.fragment))
    return out


def is_lp(path):
    return path.rstrip("/") in ("/karte", "/shukyaku", "/lp") or path.startswith(("/karte/", "/shukyaku/", "/lp/"))


OLD_IDS = {"flow", "features", "pricing", "security", "faq", "voice", "demo", "solutions", "all-features"}


class CodexRound3(unittest.TestCase):
    """Codex 3回目（2026-11-29）：リンクは HTML を解析して、実際の行き先で判定する"""

    def test_parser_resolves_tricky_forms(self):
        p = ROOT / "tools" / "_tmp_links" / "index.html"
        p.parent.mkdir(exist_ok=True)
        try:
            p.write_text('<a href="&#47;#pricing">a</a><a href="../karte/">b</a><!-- <a href="/#faq"> -->'
                         "<a href='//taxel.biz/?from=x#voice'>c</a><a href=\"/index.html#security\">d</a>"
                         '<a href="/lp">e</a>', encoding="utf-8")
            got = resolved_links(p)
        finally:
            p.unlink(); p.parent.rmdir()
        self.assertIn(("/", "pricing"), got)
        self.assertIn(("/tools/karte/", ""), got)   # 置き場所 /tools/_tmp_links/ から見た ../karte/
        self.assertIn(("/", "voice"), got)
        self.assertNotIn(("/", "faq"), got)
        self.assertIn(("/", "security"), got)
        self.assertIn(("/lp", ""), got)            # 見本の /lp が解析・解決されて出てくる
        self.assertTrue([x for x in got if is_lp(x[0])])  # その結果が LP 判定にかかる

    def test_no_link_to_old_top_anchors(self):
        bad = []
        for p in ROOT.glob("**/*.html"):
            if "node_modules" in p.parts:
                continue
            bad += [(p.relative_to(ROOT).as_posix(), f) for path, f in resolved_links(p) if path == "/" and f in OLD_IDS]
        self.assertEqual(bad, [])

    def test_keiei_links_never_reach_lps(self):
        bad = []
        for p in ROOT.glob("keiei/**/*.html"):
            bad += [(p.relative_to(ROOT).as_posix(), path) for path, f in resolved_links(p)
                    if is_lp(path)]
        self.assertEqual(bad, [])

    def test_contact_topic_is_required(self):
        for rel in ("index.html", "karte/index.html"):
            sel = re.search(r'<select\b[^>]*name="ご相談内容"[^>]*>', read(rel)).group(0)
            self.assertIn("required", sel, rel)


class SiteWide(unittest.TestCase):
    def pages(self):
        return [p for p in ROOT.glob("**/*.html") if "node_modules" not in p.parts]

    def test_no_old_top_anchors_anywhere(self):
        bad = [p.relative_to(ROOT).as_posix() for p in self.pages() if OLD_ANCHORS.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(bad, [])

    def test_keiei_has_no_karte_links(self):
        bad = [p.relative_to(ROOT).as_posix() for p in ROOT.glob("keiei/**/*.html")
               if LP_LINK.search(p.read_text(encoding="utf-8"))]
        self.assertEqual(bad, [])

    def test_short_links_go_to_karte(self):
        r = read("_redirects")
        self.assertNotRegex(r, r"(?m)^/d/\S+\s+/\?v=")
        self.assertRegex(r, r"(?m)^/d/\S+\s+/karte/\?v=R")

    def test_sitemap_has_karte(self):
        self.assertIn("<loc>https://www.taxel.biz/karte/</loc>", read("sitemap.xml"))


if __name__ == "__main__":
    unittest.main()
