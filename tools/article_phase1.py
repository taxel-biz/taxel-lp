# -*- coding: utf-8 -*-
"""記事の型（Phase 1）を全記事に入れる：更新日・目次・よくある質問・関連記事（画像つき）。

使い方（リポジトリの直下で）:
    python tools/article_phase1.py <FAQのJSONフォルダ> [--date 2026-12-24 --only keiei/foo ...] [--dry]

- 更新日：ふだんは記事の今の更新日（無ければ公開日）をそのまま使う。部品を足しただけで「更新」にしない
  （料金などの確認日が新しくなったと読者に思わせないため）。中身を本当に直した日だけ --date で付ける。

- FAQ の JSON は 1記事1ファイル（<フォルダ>__<slug>.json）。中身は
  {"slug": "keiei/foo", "thumb_big": "75万円", "thumb_small": "控除の上限", "faq": [{"q": "...", "a": "..."}]}
  faq が空の記事は、本文に既にある「よくある質問」（h3＋p）をそのまま使う。
- 何度流しても同じ結果になる（data-p1 の印がある所は作り直す）。
- 見た目は /assets/css/article.css。禁止リスト：箱・薄い色の塗り・左の色帯・絵文字は使わない。目立たせる色は brand-600 だけ。
  サムネは紺（ink）地に brand-400 の数字・白とグレーの文字（12/23 に Takeru が見た見本と同じ）。
"""
import datetime, glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTIONS = ("keiei", "column")
CSS_LINK = '<link rel="stylesheet" href="/assets/css/article.css">'


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def fmt(d):
    return d.replace("-", ".")


def load_pages():
    pages = {}
    for sec in SECTIONS:
        for f in sorted(glob.glob(os.path.join(ROOT, sec, "*", "index.html"))):
            slug = sec + "/" + re.split(r"[\\/]", f)[-2]
            if not re.fullmatch(r"[a-z]+/[a-z0-9-]+", slug):
                sys.exit(f"想定外のフォルダ名: {slug}")
            h = open(f, encoding="utf-8").read()
            if "<article" not in h:
                continue
            title = strip_tags(re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S).group(1))
            chips = re.findall(r'rounded-full">([^<]*)</span>', h)
            dp = re.search(r'"datePublished":\s*"([^"]+)"', h).group(1)
            pages[slug] = dict(f=f, h=h, title=title, aud=chips[0] if chips else "",
                               cat=chips[1] if len(chips) > 1 else "", dp=dp)
    return pages


def thumb_svg(cat, big, small):
    e = html.escape
    size = 52 if len(big) <= 3 else 40
    return ('<svg viewBox="0 0 264 150" aria-hidden="true"><rect width="264" height="150" fill="#0E1A33"/>'
            f'<text x="16" y="30" font-size="13" fill="#94a3b8" font-weight="700">{e(cat)}</text>'
            f'<text x="16" y="100" font-size="{size}" fill="#4AACF7" font-weight="800">{e(big)}</text>'
            f'<text x="16" y="130" font-size="15" fill="#fff" font-weight="700">{e(small)}</text></svg>')


def strip_old(h):
    """前回入れた Phase 1 の部品を外す（作り直すため）。"""
    h = re.sub(r'<nav class="toc" data-p1.*?</nav>\n*\s*', "", h, flags=re.S)
    h = re.sub(r'<div class="rel" data-p1.*?<!--/p1rel-->\n*', "", h, flags=re.S)
    h = re.sub(r'<script type="application/ld\+json" data-p1>.*?</script>\n', "", h, flags=re.S)
    return h


def main():
    args = sys.argv[1:]
    faqdir = args[0]
    date = args[args.index("--date") + 1] if "--date" in args else None
    dry = "--dry" in args
    only = {a.strip("/") for i, a in enumerate(args) if i > 0 and args[i - 1] == "--only"}
    if date:
        datetime.date.fromisoformat(date)  # 形が違えば止まる
        if not only:
            sys.exit("--date は --only keiei/foo（中身を直した記事）と一緒に使ってください")
    pages = load_pages()
    meta = {}
    for f in glob.glob(os.path.join(faqdir, "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        meta[d["slug"]] = d
    if only - set(pages):
        sys.exit("--only に無い記事があります: " + ", ".join(sorted(only - set(pages))))
    missing = [s for s in pages if s not in meta]
    if missing:
        sys.exit("JSON が無い記事: " + ", ".join(missing))

    report = []
    outs = []  # 全記事を作り終えてから書き込む（途中で止まっても半端に書かない）
    for slug, p in pages.items():
        prev = re.search(r'<div class="rel" data-p1 data-picks="([^"]*)"', p["h"])
        h = strip_old(p["h"])
        m = meta[slug]

        # 1. 構造化データの更新日（--date が無ければ今の更新日 → 表示の「◯◯ 更新」→ 公開日）
        dmm = re.search(r'"dateModified":\s*"([^"]+)"', h)
        shown = re.search(r'（(\d{4})\.(\d{2})\.(\d{2}) 更新）', h)
        dm = (date if slug in only else None) or (dmm.group(1) if dmm else ("-".join(shown.groups()) if shown else p["dp"]))
        datetime.date.fromisoformat(dm)
        datetime.date.fromisoformat(p["dp"])
        h = re.sub(r'\s*,\s*"dateModified":\s*"[^"]*"', "", h)
        h = re.sub(r'"dateModified":\s*"[^"]*"\s*,\s*', "", h)
        assert "dateModified" not in h, slug
        h, n = re.subn(r'("datePublished":\s*"[^"]+")', r'\1,\n  "dateModified": "%s"' % dm, h, count=1)
        assert n == 1, slug

        # 2. 表示の日付：公開 ／ 更新
        dl = re.search(r'(<p class="(?:reveal )?text-\[12\.5px\] text-slate-400 mb-(?:10|2)">)(.*?)(</p>)', h, re.S)
        assert dl, slug
        if "・" not in strip_tags(dl.group(2)) or "<a" in dl.group(2):
            sys.exit(f"{slug}: 日付の行の形が想定外 → {dl.group(2)[:80]}")
        author = strip_tags(dl.group(2)).split("・")[-1].strip()  # 最後の「・」の後ろ＝書いた人（前は日付）
        if re.search(r"\d{4}\.\d{2}\.\d{2}|公開|更新", author):
            sys.exit(f"{slug}: 書いた人の名前を読み取れません → {author}")
        newline = f'公開 <time datetime="{p["dp"]}">{fmt(p["dp"])}</time>'
        if dm != p["dp"]:
            newline += f' ／ 更新 <time datetime="{dm}">{fmt(dm)}</time>'
        newline += f'・{html.escape(author)}'
        h = h[:dl.start(2)] + newline + h[dl.end(2):]

        # 本文の範囲（.article の div ～ 執筆欄の手前）
        a0 = re.search(r'<div class="(?:reveal )?article[^"]*">', h).end()
        box = re.search(r'<div class="(?:reveal )?mt-12 (?:bg-slate-50 border border-slate-200 rounded-2xl p-6|border-t border-slate-200 pt-6)"', h)
        assert box, slug
        a1 = h.rfind("</div>", 0, box.start())
        body = h[a0:a1]

        # 3. 本文の「関連記事：」の行 → 関連記事の候補にして、行は外す
        picks = [u for u in prev.group(1).split() if u in pages] if prev else []  # 前回、本文の行から拾った分
        own = list(picks)
        rl = re.search(r'\s*<p>関連記事：(.*?)</p>', body, re.S)
        if rl:
            hrefs = re.findall(r'href="([^"]*)"', rl.group(1))
            ok = [re.fullmatch(r"/([a-z]+/[a-z0-9-]+)/", u) for u in hrefs]
            names = re.sub(r"<a [^>]*>.*?</a>", "", rl.group(1), flags=re.S)
            n_a = len(re.findall(r"<a\b", rl.group(1)))
            if hrefs and n_a == len(hrefs) and all(o and o.group(1) in pages for o in ok) \
                    and not re.sub(r"[／\s]", "", names):
                for o in ok:
                    u = o.group(1)
                    if u != slug and u not in picks:
                        picks.append(u)
                body = body[:rl.start()] + body[rl.end():]
            else:  # 記事一覧に無い行き先や説明文がある行は消さずに残す
                report.append(f"{slug}: 関連記事の行は残しました（一覧に無い行き先か説明文あり）")
        own = list(picks)

        # 4. よくある質問
        faq = []
        old = re.search(r'<h2([^>]*)>よくある質問</h2>(.*?)(?=<h2|\Z)', body, re.S)
        mine = bool(old) and '<dl class="faq" data-p1>' in old.group(2)  # このスクリプトが作ったもの
        if old and m["faq"] and not mine:
            sys.exit(f"{slug}: 本文に元からよくある質問があるのに、JSON にも質問があります")
        h2attrs = ""
        if old and not m["faq"]:
            seg = old.group(2)
            h2attrs = old.group(1)
            if mine:  # 前回の変換済み
                faq = [(q, a) for q, a in re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", seg, re.S)]
                n_q = seg.count("<dt>")
            else:
                faq = [(q.strip(), a.strip()) for q, a in
                       re.findall(r"<h3[^>]*>(.*?)</h3>\s*<p>(.*?)</p>", seg, re.S)]
                n_q = len(re.findall(r"<h3\b", seg))
            if not faq or len(faq) != n_q:
                sys.exit(f"{slug}: よくある質問の形（h3＋p）を全部は読み取れません（{len(faq)}/{n_q}）")
            rest = re.sub(r"<h3[^>]*>.*?</h3>\s*<p>.*?</p>", "", seg, flags=re.S)
            rest = re.sub(r'<dl class="faq" data-p1>.*?</dl>', "", rest, flags=re.S)
            if rest.strip():
                report.append(f"{slug}: よくある質問の中に h3＋p 以外が残っています → {strip_tags(rest)[:60]}")
            body = body[:old.start()] + "@@FAQ@@" + rest.rstrip() + "\n\n    " + body[old.end():]
        elif m["faq"]:
            if old:
                body = body[:old.start()] + body[old.end():]
            faq = [(html.escape(x["q"]), html.escape(x["a"])) for x in m["faq"]]
            h2s = list(re.finditer(r"<h2[^>]*>(.*?)</h2>", body, re.S))
            if h2s and strip_tags(h2s[-1].group(1)).startswith("まとめ"):
                i = h2s[-1].start()
                body = body[:i] + "@@FAQ@@\n\n    " + body[i:]
            else:
                body = body.rstrip() + "\n\n    @@FAQ@@\n\n  "
        if faq:
            blk = (f'<h2{h2attrs}>よくある質問</h2>\n<dl class="faq" data-p1>' +
                   "".join(f"<dt>{q}</dt><dd>{a}</dd>" for q, a in faq) + "</dl>")
            body = body.replace("@@FAQ@@", blk, 1)
            ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": strip_tags(q),
                 "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in faq]}
            ld_html = ('<script type="application/ld+json" data-p1>\n' +
                       json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n</script>\n")
        else:
            ld_html = ""
            report.append(f"{slug}: よくある質問なし")

        # 5. 見出しに id を振り、目次を作る（元からある id は残す。無い見出しだけ s1, s2… を振る）
        used = set(re.findall(r'\sid="([^"]+)"', h[:a0] + h[a1:])) | set(
            re.findall(r'\sid="([^"]+)"', re.sub(r"<h2\b[^>]*data-p1id[^>]*>", "", body)))
        heads = []
        c = [0]

        def addid(mm):
            attrs, inner = mm.group(1) or "", mm.group(2)
            ex = re.search(r'\sid="([^"]+)"', attrs)
            if ex and "data-p1id" not in attrs:  # 元からある id はそのまま
                hid = ex.group(1)
            else:
                c[0] += 1
                while f"s{c[0]}" in used:
                    c[0] += 1
                hid = f"s{c[0]}"
                attrs = re.sub(r'\s(?:id="[^"]*"|data-p1id)', "", attrs) + f' id="{hid}" data-p1id'
            used.add(hid)
            heads.append((hid, strip_tags(inner)))
            return f"<h2{attrs}>{inner}</h2>"
        body = re.sub(r"<h2(\s[^>]*)?>(.*?)</h2>", addid, body, flags=re.S)
        if len(heads) != len(set(x for x, _ in heads)):
            sys.exit(f"{slug}: 見出しの id が重なりました")
        if len(heads) >= 3:
            toc = ('<nav class="toc" data-p1 aria-label="目次"><div class="h">この記事の内容</div><ol>' +
                   "".join(f'<li><a href="#{html.escape(i)}">{html.escape(t)}</a></li>' for i, t in heads) +
                   "</ol></nav>\n\n    ")
            i = body.find("<h2")
            body = body[:i] + toc + body[i:]

        h = h[:a0] + body + h[a1:]
        if ld_html:  # 本文を戻したあとで head に足す（先に足すと位置がずれる）
            h = h.replace("</head>", ld_html + "</head>", 1)

        # 6. 関連記事（本文で挙げていた記事 → 同じカテゴリ → 同じ欄・同じ読者、新しい順）
        others = sorted((s for s in pages if s != slug), key=lambda s: pages[s]["dp"], reverse=True)
        sec = slug.split("/")[0]
        for rule in (lambda s: pages[s]["cat"] == p["cat"],
                     lambda s: s.split("/")[0] == sec and pages[s]["aud"] == p["aud"],
                     lambda s: s.split("/")[0] == sec):
            for s in others:
                if len(picks) >= 3:
                    break
                if s not in picks and rule(s):
                    picks.append(s)
        picks = picks[:max(3, len(own))]  # 本文で挙げていた記事は4本以上でも全部出す
        rel = f'<div class="rel" data-p1 data-picks="{html.escape(" ".join(own))}"><div class="h">あわせて読みたい</div>'
        for s in picks:
            q = pages[s]
            rel += (f'<a href="/{s}/">{thumb_svg(q["cat"], meta[s]["thumb_big"], meta[s]["thumb_small"])}'
                    f'<div><div class="c">{html.escape(q["cat"])}</div><div class="t">{html.escape(q["title"])}</div></div></a>')
        rel += "</div><!--/p1rel-->\n"
        box = re.search(r'\s*<div class="(?:reveal )?mt-12 (?:bg-slate-50 border border-slate-200 rounded-2xl p-6|border-t border-slate-200 pt-6)"', h)
        h = h[:box.start()] + "\n\n  " + rel + "  " + re.sub(r'<div class="(reveal )?mt-12 bg-slate-50 border border-slate-200 rounded-2xl p-6"',
                     r'<div class="\1mt-12 border-t border-slate-200 pt-6"', h[box.start():].lstrip(), count=1)
        # 7. CSS
        if CSS_LINK not in h:
            h = re.sub(r'(<link rel="stylesheet" href="/assets/css/tw-[a-z]+\.css">)',
                       lambda mm: mm.group(1) + "\n" + CSS_LINK, h, count=1)
            assert CSS_LINK in h, slug

        outs.append((p["f"], h))
    if not dry:
        for f, h in outs:
            open(f, "w", encoding="utf-8", newline="").write(h)
    print(f"{len(pages)} 本を処理しました（{'試し・書き込みなし' if dry else '書き込み済み'}）")
    for r in report:
        print(" -", r)


if __name__ == "__main__":
    main()
