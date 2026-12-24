# -*- coding: utf-8 -*-
"""アフィリ記事の型（Phase 3）：目次の前の結論カード・商品ごとの公式サイトの画像とボタン2つ・クリックの計測。

使い方（リポジトリの直下で）:
    python tools/article_affiliate.py [--dry]
    → このあと必ず python tools/article_phase1.py <FAQのJSONフォルダ> を流す（目次・FAQ を作り直すため）

- ベンチマーク（出水田鮮魚の比較記事）の型。2026-12-24 Takeru「ベンチマークのデザインぱくろー」「この型で進めて」
- ロゴは使わない。画像は各社の公式サイトの画面を筆者が撮ったもの（出典と撮影日を書く）
- 提携で変わるのはリンク（aff=True＋ASP の URL）と PR の印だけ。リンクの URL は ASP の配ったまま書き換えない
- クリックは /assets/js/track.js の aff_click で数える（data-product・data-pos・data-aff）
- 何度流しても同じ結果になる（<!--p3:…--> の印の中を作り直す）
- 見た目は /assets/css/article.css の .c3* / .p3*（禁止リストの例外：アフィリの結論カードは角丸・薄い青の塗り可）
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape
TRACK = '<script src="/assets/js/track.js" defer></script>'

# 記事ごとの商品。数字は記事の本文（表・注記）と同じものだけを書く
ARTICLES = {
    "keiei/kakutei-shinkoku-app": {
        "title": "先に結論：4つの確定申告アプリ",
        "asof": "（2026年11月時点・料金は12月24日に確認）",
        "shot_date": "2026年12月24日",
        "stats": ("2年間の実額", "点数（100点満点）", "スマホ・料金・消費税"),
        "camp_date": "2026年12月24日",
        "table_h2": "4つの確定申告アプリの比較表",
        "sections": [("選び方：", """<h2 id="shurui">確定申告ソフトの種類：スマホアプリ・パソコン・国税庁の作成コーナー</h2>
    <p>確定申告に使う道具の代表的な分け方は、次の3つです。この記事で比べた4つは、どれも「クラウド型の会計ソフト」で、スマホのアプリとパソコンのブラウザの両方から使えます。違いは、スマホでどこまでできるかです。</p>
    <div class="tablewrap"><table>
      <tr><th>種類</th><th>例</th><th>帳簿</th><th>申告書の作成・提出</th><th>費用</th></tr>
      <tr><td>スマホで申告まで完結するアプリ</td><td>マネーフォワード クラウド確定申告・freee会計・タックスナップ</td><td>スマホで入力・レシート撮影</td><td>スマホで作成し、e-Taxで提出（マイナンバーカードと対応スマホが必要）</td><td>年1万円前後から（この記事の比較表）</td></tr>
      <tr><td>入力はスマホ、申告書はパソコンのソフト</td><td>やよいの青色申告 オンライン</td><td>スマホで入力・レシート取込</td><td>パソコンで作成。スマホは電子署名だけ</td><td>セルフプランは初年度0円（条件あり）</td></tr>
      <tr><td>国税庁の確定申告書等作成コーナー</td><td>国税庁のWebサイト</td><td>作れない（帳簿は別に用意）</td><td>スマホでも作成・e-Taxで送信できる</td><td>無料</td></tr>
    </table></div>
    <p>事業の帳簿を会計ソフトでつける人は、上の2つが選択肢です。会社員の医療費控除やふるさと納税のように、帳簿の要らない申告なら作成コーナーで足ります。</p>

    <h2 id="merit">アプリで確定申告するメリット・デメリット</h2>
    <h3>メリット</h3>
    <ul>
      <li>レシートを撮る・明細を取り込むといった日々の入力を、すきま時間にスマホで済ませられる</li>
      <li>申告書の作成からe-Taxでの提出まで、税務署に行かずに終えられる（スマホで完結するアプリの場合）</li>
      <li>青色申告の65万円の控除は、複式簿記などの要件に加えて期限内のe-Taxが条件の1つ。2027年分からは、65万円以上の控除に期限内のe-Taxが必要になる（くわしくは<a href="/keiei/aoiro-shiroiro-chigai/">青色申告と白色申告の違い</a>）</li>
    </ul>
    <h3>デメリット</h3>
    <ul>
      <li>スマホで提出まで済ませられる3つ（マネーフォワード・freee・タックスナップ）では、マイナンバーカードと、カードを読み取れるスマホが要る</li>
      <li>消費税の申告は、いちばん安いプランでは使えないことが多い（マネーフォワードはパーソナル以上、freeeはスタンダード以上）</li>
      <li>画面が小さいので、1年分の帳簿を見直す作業はパソコンのほうが楽。やよいのように、申告書はパソコンで作るものもある</li>
      <li>使い続けると毎年の費用がかかる（2年間の実額は比較表を参照）</li>
    </ul>

    """)],
        "items": [
            dict(id="mf", rank=1, tie=False, name="マネーフォワード クラウド確定申告", feat="スマホで記帳から提出まで・家計簿アプリと連携",
                 v1="21,600円", v1sub="パーソナルミニを年払いで2年", v2="66.4点", free="1か月無料", freesub="無料トライアル・終わっても自動で有料にならない",
                 camp="1か月の無料トライアル（終わっても自動で有料のプランにはならない）",
                 url="https://biz.moneyforward.com/tax_return/", aff=False, price="https://biz.moneyforward.com/tax_return/price/",
                 h3="1位 マネーフォワード クラウド確定申告", src="マネーフォワード クラウド確定申告", img=(721, 549)),
            dict(id="freee", rank=2, tie=True, name="freee会計（個人）", feat="スマホで消費税の申告まで（スタンダード以上・簡易課税と2割特例）",
                 v1="23,520円", v1sub="スターターを年払いで2年", v2="65.1点", free="最大1か月無料", freesub="各プラン（一部の機能を除く）・過ぎると無料プランに",
                 camp="各プランを最大1か月無料で試せる（一部の機能を除く。過ぎると自動で無料プランに切り替わる）。年払いにすると月払いより約45%安い（スターター）",
                 url="https://www.freee.co.jp/personal-business/accounting/", aff=False, price="https://www.freee.co.jp/personal-business/accounting/pricing/",
                 h3="2位（同点）freee会計（個人）", src="freee会計", img=(728, 543)),
            dict(id="taxnap", rank=2, tie=True, name="タックスナップ", feat="レシートを撮ってスワイプで仕分け",
                 v1="23,520円", v1sub="カンタンプランを年払いで2年", v2="65.1点", free="3日間無料", freesub="カンタン・安心プランの最初の3日間",
                 camp="カンタン・安心プランは最初の3日間無料（公式は「キャンペーン中」と表示。終わる日の記載なし）。トライアル中はいつでも無料で解約でき、終わる前にメールで知らせると公式に記載",
                 url="https://taxnap.com/", aff=False, price=None,
                 h3="2位（同点）タックスナップ", src="タックスナップ", img=(721, 549)),
            dict(id="yayoi", rank=4, tie=False, name="やよいの青色申告 オンライン", feat="入力はスマホ、申告書はパソコンで作る",
                 v1="11,800円", v1sub="セルフプラン・1年目0円", v2="50.0点", free="初年度0円", freesub="セルフ・ベーシック／2027年3月15日までの申し込み・1事業者1回",
                 camp="初年度無償キャンペーン：セルフ・ベーシックが初年度0円、トータルは初年度半額（初年度 年19,800円・税抜）。2027年3月15日までの申し込み・1事業者1回",
                 url="https://px.a8.net/svt/ejp?a8mat=4BGBN2+EUNA0I+35XE+5YJRM", aff=True,
                 price="https://www.yayoi-kk.co.jp/shinkoku/aoiroshinkoku/price/",
                 h3="4位 やよいの青色申告 オンライン", src="やよいの青色申告 オンライン", img=(721, 549)),
        ],
    },
}


def link(it, pos, label, cls, url=None):
    u = url or it["url"]
    a = 1 if (it["aff"] and u == it["url"]) else 0
    rel = "sponsored nofollow noopener" if a else "noopener"
    return (f'<a class="{cls}" href="{E(u)}" rel="{rel}" target="_blank" data-product="{it["id"]}" '
            f'data-pos="{pos}" data-aff="{a}">{E(label)}</a>')


def block(name, inner):
    return f"<!--p3:{name}-->{inner}<!--/p3:{name}-->"


def put(h, name, inner, find_original):
    """印があれば中身を差し替え、無ければ元の要素（find_original の範囲）と入れ替える"""
    o, c = h.count(f"<!--p3:{name}-->"), h.count(f"<!--/p3:{name}-->")
    if o != c or o > 1:
        raise ValueError(f"印 p3:{name} の数がおかしい（開き{o}・閉じ{c}）")
    m = re.search(rf"<!--p3:{re.escape(name)}-->.*?<!--/p3:{re.escape(name)}-->", h, re.S)
    if m:
        return h[:m.start()] + block(name, inner) + h[m.end():]
    a, b = find_original(h)
    return h[:a] + block(name, inner) + h[b:]


def build(slug, cfg, h):
    base = f"/{slug}/img/"
    s1, s2, s2sub = cfg["stats"]
    cards = ""
    for it in cfg["items"]:
        w, hh = it["img"]
        cards += (
            f'<div class="c3"><div class="c3h"><span class="c3rk r{it["rank"]}">{it["rank"]}<small>位</small></span>'
            f'<span class="c3nm">{E(it["name"])}</span>{"<span class=c3tie>同点</span>" if it["tie"] else ""}'
            f'{"<span class=c3pr>PR</span>" if it["aff"] else ""}</div>'
            f'<div class="c3b"><a class="c3img" href="#p-{it["id"]}" data-product="{it["id"]}" data-pos="top_img">'
            f'<img src="{base}{it["id"]}_top.jpg" width="{w}" height="{hh}" alt="{E(it["src"])}の公式サイト" loading="lazy"></a>'
            f'<div class="c3r"><div class="c3ft"><span>特徴</span>{E(it["feat"])}</div>'
            f'<div class="c3st"><div><em>{E(s1)}</em><b>{E(it["v1"])}</b><i>{E(it["v1sub"])}</i></div>'
            f'<div><em>{E(s2)}</em><b>{E(it["v2"])}</b><i>{E(s2sub)}</i></div></div></div></div>'
            f'<div class="c3cp"><div><em>無料で試す</em><i>{E(it["freesub"])}</i></div><b>{E(it["free"])}</b></div>'
            f'<div class="c3bt">{link(it, "top", "公式サイトを見る", "c3go")}'
            f'<a class="c3sub" href="#p-{it["id"]}" data-product="{it["id"]}" data-pos="top_more">詳しく見る</a></div></div>')
    top = (f'<section class="c3wrap" aria-label="{E(cfg["title"])}"><div class="c3title">{E(cfg["title"])}<span>{E(cfg["asof"])}</span></div>'
           + cards +
           f'<p class="c3note">画像は各社の公式サイトを{E(cfg["shot_date"])}に筆者が撮影したものです。PR の印は、このリンクからお申し込みがあると当サイトが紹介料を受け取るもので、'
           '順位は紹介料の有無ではなく記事内のルールで決めています。料金は税抜・2年間の実額は筆者の計算です。</p></section>\n\n    ')

    def at_toc(x):
        i = x.find('<nav class="toc"')
        if i < 0:
            raise ValueError("目次が見つかりません（先に article_phase1.py を流す）")
        return i, i
    h = put(h, "top", top, at_toc)

    for it in cfg["items"]:
        pid = it["id"]
        w, hh = it["img"]
        prn = '<p class="p3prnote">PR（広告）：下の画像とボタンは広告リンクです。</p>' if it["aff"] else ""
        fig = (prn + f'<figure class="p3shot">{link(it, "section_img", "", "p3img")[:-4]}'
               f'<img src="{base}{pid}_top.jpg" width="{w}" height="{hh}" alt="{E(it["src"])}の公式サイトのトップページ" loading="lazy"></a>'
               f'<figcaption>出典：{E(it["src"])} 公式サイト（{E(cfg["shot_date"])}に筆者が撮影）</figcaption></figure>')

        def after_h3(x, it=it):
            m = re.search(r'<h3(?: id="p-[\w-]+")?>' + re.escape(it["h3"]) + r"</h3>", x)
            if not m:
                raise ValueError(f'見出し「{it["h3"]}」が見つかりません')
            return m.end(), m.end()
        h = put(h, f"fig:{pid}", "\n    " + fig, after_h3)
        h = re.sub(r"<h3>" + re.escape(it["h3"]) + "</h3>", f'<h3 id="p-{pid}">{E(it["h3"])}</h3>', h, count=1)

        sec = ('<div class="p3sec">' + link(it, "section", "公式サイトを見る", "c3go")
               + (link(it, "section_price", "料金ページを見る", "c3sub", it["price"]) if it["price"] else "") + "</div>")
        if it["aff"]:
            sec = '<p class="p3prnote">PR（広告）：下の「公式サイトを見る」は広告リンクです。</p>' + sec
        for k, v in (("id", pid), ("pos", "x")):
            if not re.fullmatch(r"[a-z0-9_-]+", v):
                raise ValueError(f"{k} の形が想定外: {v}")

        def old_button(x, it=it):
            hm = re.search(r'<h3 id="p-' + it["id"] + '">', x)
            nx = re.search(r"<h[23][ >]", x[hm.end():]) if hm else None
            if not hm:
                raise ValueError(f'{it["name"]} の節の見出しが見つかりません')
            end = x.find("</article>", hm.end())
            lo, hi = hm.end(), (hm.end() + nx.start()) if nx else (end if end > 0 else len(x))
            part = x[lo:hi]
            if it["aff"]:
                found = re.findall(r'<div class="my-6 rounded-xl border border-slate-200 bg-slate-50 px-5 py-4', part)
            else:
                found = re.findall(r'<p><a class="btn" href="' + re.escape(it["url"]) + '"', part)
            if len(found) != 1:
                raise ValueError(f'{it["name"]} の元のボタンが節の中に {len(found)} 個')
            x = part
            off = lo
            if it["aff"]:  # 元の「PR（広告）」の箱。A8 の計測の画像（1×1）は箱の外に残す
                m = re.search(r'<div class="my-6 rounded-xl border border-slate-200 bg-slate-50 px-5 py-4[^"]*">(?:(?!</div>).)*?'
                              + re.escape(it["url"]) + r".*?</div>", x, re.S)
            else:
                m = re.search(r'<p><a class="btn" href="' + re.escape(it["url"]) + r'" rel="noopener">[^<]*</a></p>', x)
            if not m:
                raise ValueError(f'{it["name"]} の元のボタンが見つかりません')
            return off + m.start(), off + m.end()
        pix = []
        if "<!--p3:sec:" + pid + "-->" not in h:  # 初回：元の箱の中の A8 の計測画像（1×1）を箱の外に残す
            a, b = old_button(h)
            pix = re.findall(r'<img\b[^>]*src="https://www\d*\.a8\.net/0\.gif[^"]*"[^>]*>', h[a:b])
        h = put(h, f"sec:{pid}", sec, old_button)
        if pix:
            h = h.replace(f"<!--/p3:sec:{pid}-->", f"<!--/p3:sec:{pid}-->" + "".join(pix), 1)
    # 比較表の商品名に小さな画像（その表の中で、名前のセルがちょうど1つのときだけ）
    for k in ("table_h2", "camp_date"):  # 型の記事は全部この設定を持つ（無ければ止める）
        if not cfg.get(k):
            raise ValueError(f"設定 {k} がありません")
    hm = re.search(r"<h2[^>]*>" + re.escape(cfg["table_h2"]) + "</h2>", h)
    if not hm:
        raise ValueError("比較表の見出しが見つかりません")
    t0 = h.find("<table", hm.end()); t1 = h.find("</table>", t0)
    if t0 < 0 or t1 < 0:
        raise ValueError("比較表が見つかりません")
    tbl = h[t0:t1]
    for it in cfg["items"]:
        w, hh = it["img"]
        cell = (f'<img class="p3ti" src="{base}{it["id"]}_top.jpg" width="{w}" height="{hh}" alt="" loading="lazy">')
        mk = re.search(rf"<!--p3:tbl:{it['id']}-->.*?<!--/p3:tbl:{it['id']}-->", tbl, re.S)
        if tbl.count(f"<!--p3:tbl:{it['id']}-->") > 1 or (mk and f"{E(it['name'])}</td>" not in tbl[mk.end():mk.end() + len(E(it['name'])) + 5]):
            raise ValueError(f'比較表の「{it["name"]}」の印がおかしい')
        if mk:
            tbl = tbl[:mk.start()] + block(f"tbl:{it['id']}", cell) + tbl[mk.end():]
        else:
            n = tbl.count(f"<td>{E(it['name'])}</td>")
            if n != 1:
                raise ValueError(f'比較表に「{it["name"]}」のセルが {n} 個')
            tbl = tbl.replace(f"<td>{E(it['name'])}</td>", f"<td>{block('tbl:' + it['id'], cell)}{E(it['name'])}</td>", 1)
    h = h[:t0] + tbl + h[t1:]

    # キャンペーン・お試し（商品の節の画像の下）
    for it in cfg["items"]:
        line = (f'<p class="p3camp"><span>キャンペーン・お試し</span>{E(it["camp"])}'
                f'<small>（{E(cfg["camp_date"])}に公式サイトで確認。変わることがあります）</small></p>')
        def after_fig(x, it=it):
            m = re.search(rf"<!--/p3:fig:{it['id']}-->", x)
            if not m:
                raise ValueError(f'{it["name"]} の画像の印が見つかりません')
            return m.end(), m.end()
        h = put(h, f"camp:{it['id']}", line, after_fig)

    # 新しい節（指定の h2 の前）
    for i, (head, sec_html) in enumerate(cfg.get("sections", [])):
        def before_h2(x, head=head):
            ms = [m for m in re.finditer(r"<h2\b[^>]*>(.*?)</h2>", x, re.S) if re.sub(r"<[^>]+>", "", m.group(1)).startswith(head)]
            if len(ms) != 1:
                raise ValueError(f"見出し「{head}」が {len(ms)} 個")
            return ms[0].start(), ms[0].start()
        h = put(h, f"sec{i}", sec_html, before_h2)

    if not re.search(r'<script[^>]+src="/assets/js/track\.js', h):
        if "</body>" not in h:
            raise ValueError("</body> が見つかりません")
        h = h.replace("</body>", TRACK + "\n</body>", 1)
    return h


def main():
    dry = "--dry" in sys.argv
    outs = []
    for slug, cfg in ARTICLES.items():
        f = os.path.join(ROOT, slug, "index.html")
        for it in cfg["items"]:
            if not os.path.exists(os.path.join(ROOT, slug, "img", f'{it["id"]}_top.jpg')):
                sys.exit(f'{slug}: 画像 img/{it["id"]}_top.jpg がありません')
        h = open(f, encoding="utf-8").read()
        try:
            outs.append((f, build(slug, cfg, h)))
        except ValueError as e:
            sys.exit(f"{slug}: {e}")
    if not dry:
        for f, h in outs:
            open(f, "w", encoding="utf-8", newline="").write(h)
    print(f"{len(outs)} 本（{'試し' if dry else '書き込み済み'}）")


if __name__ == "__main__":
    main()
