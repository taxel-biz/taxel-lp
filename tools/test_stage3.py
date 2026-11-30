# -*- coding: utf-8 -*-
"""3段目（設計 08 §7-3）：/column/ の17本に /karte/ の CTA、まとめ記事 komonsaki-follow。
  python -m unittest tools.test_stage3
"""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COL = ROOT / "column"

KARTE = ["ai-yomitori-jissoku", "ai-zeirishi", "chusho-data", "denshi-chobo", "invoice-keikasochi",
         "kaikei-jimusho-ai", "kaiyaku-boushi", "kicho-genkai", "kitai-gap", "komonryo-iriguchi",
         "mas-kanza", "setsumei-shiryo", "teian-kingaku", "teian-mae-shitsumon",
         "wakate-mendan-makaseru", "warui-suuji-tsutaekata", "zeirishi-hojokin", "komonsaki-follow"]
SHUKYAKU = ["zeirishi-shukyaku", "zeirishi-google-map", "zeirishi-homepage"]
# 社長向けの5本：税理士向けの商品へ誘導しない（/shindan/ のまま）
OWNER = ["hojokin-shimekiri", "mensetsu-shitsumon", "shikinguri-yosoku", "shisanhyo-yomikata",
         "shokyaku-shisan-kakuju"]
BANNED = ["検討する", "強化する", "見直す", "整理しましょう"]
GUIDE = "komonsaki-follow"
STAGE2 = "65a8795"  # 2段目の公開コミット（社長向け5本はここから変えない）


def read(slug):
    return (COL / slug / "index.html").read_bytes().decode("utf-8")


def cta_meta(s):
    m = re.search(r'<meta name="taxel:cta" content="([a-z]+)">', s)
    return m.group(1) if m else None


class Stage3(unittest.TestCase):
    def test_every_column_is_classified(self):
        have = sorted(d.name for d in COL.iterdir() if (d / "index.html").is_file())
        self.assertEqual(have, sorted(KARTE + SHUKYAKU + OWNER))

    def test_karte_articles_declare_and_link(self):
        for slug in KARTE:
            s = read(slug)
            with self.subTest(slug=slug):
                self.assertEqual(cta_meta(s), "karte")
                top = s.index('href="/karte/?from=column_%s_top"' % slug)
                bottom = s.index('href="/karte/?from=column_%s_bottom"' % slug)
                self.assertLess(top, s.index("<h2"))
                self.assertGreater(bottom, s.rindex("<h2"))
                self.assertLess(bottom, s.index("</article>"))
                self.assertNotIn("var TARGETS", s)
                self.assertEqual(s.count('<script src="/assets/js/track.js" defer></script>'), 1)
                self.assertNotIn("/shindan/", s)

    def test_one_cta_box_at_each_end(self):
        for slug in KARTE:
            s = read(slug)
            with self.subTest(slug=slug):
                art = s[s.index("<article"): s.index("</article>")]
                self.assertEqual(art.count("この記事の特典"), 2)
                self.assertEqual(art.count('href="/download/"'), 1)

    def test_owner_articles_same_as_last_commit(self):
        # 2段目の公開コミット（共通ナビまで）から、1バイトも変えない（HEAD が進んでも基準は固定）
        for slug in OWNER:
            f = "column/%s/index.html" % slug
            r = subprocess.run(["git", "diff", "--quiet", STAGE2, "--", f], cwd=ROOT)
            with self.subTest(slug=slug):
                self.assertEqual(r.returncode, 0)

    def test_owner_articles_untouched(self):
        for slug in OWNER:
            s = read(slug)
            with self.subTest(slug=slug):
                self.assertIsNone(cta_meta(s))
                self.assertIn("/shindan/", s)
                art = s[s.index("<article"): s.index("</article>")]  # ヘッダーの共通ナビは除く
                self.assertIsNone(re.search(r'href="/(karte|shukyaku)/', art))

    def test_no_banned_words_in_new_boxes(self):
        for slug in KARTE:
            s = read(slug)
            boxes = re.findall(r"この記事の特典.*?</div>\s*</div>", s, re.S)
            with self.subTest(slug=slug):
                for b in boxes:
                    for w in BANNED:
                        self.assertNotIn(w, b)


class Guide(unittest.TestCase):
    def setUp(self):
        self.s = read(GUIDE)

    def test_head(self):
        s = self.s
        self.assertIn('<link rel="canonical" href="https://www.taxel.biz/column/%s/">' % GUIDE, s)
        self.assertIn("<title>顧問先フォローの仕組み化ガイド", s)
        self.assertNotIn("zeirishi-shukyaku", s)
        self.assertNotIn("/shukyaku/", s[s.index("<article"): s.index("</article>")])  # 共通ナビは除く
        self.assertNotIn("noindex", s)

    def test_internal_links_resolve(self):
        for slug in set(re.findall(r'href="/column/([a-z0-9-]+)/"', self.s)):
            with self.subTest(slug=slug):
                self.assertTrue((COL / slug / "index.html").is_file())

    def test_no_numbers_as_claims(self):
        # 数字は統計・金額・割合に使わない。数字を含む文（タグの切れ目と「。」で区切る）を全文で、
        # 下の承認済みの一覧（段の番号・「5つの段」・手順の数・リンク先の記事の題名）と完全に一致させる。
        # 文が1つ増えても、言い回しが1文字変わっても失敗する（中身を見て承認してから一覧を直す）。
        # 日付として除くのは、見出し直下の「公開／更新」の行だけ
        APPROVED = ['1 期待を聞く', '2 数字の意味まで届ける', '3 悪い数字も同じ順番で伝える', '4 質問してから、金額で提案する', '5 担当者に任せられる形にする', '5つの原則と、送る前のチェックリストは', '5つの型は', '5つの段', '5つの段に共通するのは、', '5つの段を、顧問先ごとのカルテで回す', 'その3社の次の面談で、1枚目に結論を一言置く。', 'まとめ：今月やること3つ', '中小企業の統計7つ', '悪い数字は「見かけ」と「中身」に分けて話し、最後は「次に確かめること」を1つ決めて終えましょう。', '提案の前に聞く5つの質問', '提案を金額で出す6つの段階', '月次報告の1枚目', '月次報告の1枚目', '月次報告は、1枚目に結論を置き、科目は丸め、数字は比較と並べ、提案は1つに絞ると、最後まで聞いてもらいやすくなります。', '段1\u3000期待を聞く：顧問料の話より先に', '段1：次の決算報告で期待を聞き、「含まれる／含まれない」を1枚にする', '段2\u3000数字の意味まで届ける：1枚目に結論', '段2の型だけで構いません。', '段2：次の月次報告の1枚目に、結論を一言だけ置く', '段3\u3000悪い数字も同じ順番で伝える', '段4\u3000質問してから、金額で提案する', '段4：提案の前に実態を聞き、打ち手を1つに絞って金額で示す', '段5\u3000担当者に任せられる形にする', '段5：話す順番の型を1枚にして、任せる顧問先を1社だけ決める', '決算書を入れると、5つの段のうち「届ける・伝える・提案する」に使う面談資料の下書きをAIが作ります。', '渡すものと、同席を減らす4つの段階は', '結論：フォローは「聞く → 届ける → 伝える → 提案する → 任せる」の5つの段', '聞いたあとは、「顧問料に含まれること／含まれないこと」を1枚にして渡します。', '試算表を渡すだけで終わらせず、1枚目に結論を置いた説明資料にする', '面談の最後に「次に確かめること」を1つ決め、メモに残す。', '顧問先を3社だけ選ぶ。', '顧問先フォローの仕組み化ガイド｜期待を聞く・数字を届ける・提案を金額で出す、5つの段と最初の一手']
        body = self.s[self.s.index("<h1"): self.s.index("</article>")]
        # 見出しの閉じタグの直後にある、日付と著者だけの行（形を固定）を1つだけ除く
        DATE_LINE = (r'</h1>\s*<p class="[^"]*">公開 <time datetime="\d{4}-\d{2}-\d{2}">\d{4}\.\d{2}\.\d{2}</time>'
                     r'・更新 <time datetime="\d{4}-\d{2}-\d{2}">\d{4}\.\d{2}\.\d{2}</time>・taXel 編集部（平澤 建）</p>')
        body, n = re.subn(DATE_LINE, "</h1>", body, count=1)
        self.assertEqual(n, 1)
        text = re.sub(r"<[^>]+>", "\n", body)
        got = sorted(sen.strip() for line in text.split("\n") for sen in re.split(r"(?<=。)", line)
                     if re.search(r"[0-9０-９]", sen))
        self.assertEqual(got, sorted(APPROVED))

    def test_no_banned_words(self):
        for w in BANNED:
            self.assertNotIn(w, self.s)

    def test_listed(self):
        idx = (ROOT / "taxel_column" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(idx.count('href="/column/%s/"' % GUIDE), 1)
        sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("<loc>https://www.taxel.biz/column/%s/</loc>" % GUIDE, sm)


if __name__ == "__main__":
    unittest.main()
