# -*- coding: utf-8 -*-
"""記事に図を入れる（Phase 2）：アイキャッチ（紺地）と、本文の図。

使い方（リポジトリの直下で）:
    python tools/article_figs.py [--dry]

- 図は <!--p2:名前--> … <!--/p2:名前--> で囲む。流すたびに一度外してから入れ直すので、何度流しても同じ結果になる。
- 図の数字は、その記事の本文（表・注記）に書いてある数字だけを使う。新しい数字を足すときは、本文にも同じ数字と出典を書く。
- 色：紺（ink #0E1A33）地に brand-400 #4AACF7、本文の図は ink とグレー、目立たせる1か所だけ brand-600 #1645C4。
  禁止リスト：箱・薄い色の塗り・左の色帯・絵文字・同じ大きさのカード3枚は使わない。見た目は /assets/css/article.css。
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INK, ACC, GLOW, GRAY, LIGHT = "#0E1A33", "#1645C4", "#4AACF7", "#94a3b8", "#cbd5e1"
E = html.escape


def eye(label, title, lead, big, unit, side, note):
    """アイキャッチ（1200×630）。side は右側の小さな数字 [(説明, 値), …] を2つまで。"""
    s = [f'<div class="eye"><svg viewBox="0 0 1200 630" role="img" aria-label="{E(title)}。{E(lead)}{E(big)}{E(unit)}。{E("。".join(k + v for k, v in side))}">',
         f'<rect width="1200" height="630" fill="{INK}"/>',
         f'<text x="80" y="120" font-size="28" fill="{GRAY}" font-weight="700">{E(label)}</text>',
         f'<text x="80" y="205" font-size="{64 if len(title) <= 16 else 54}" fill="#fff" font-weight="800">{E(title)}</text>',
         f'<text x="80" y="300" font-size="30" fill="{LIGHT}">{E(lead)}</text>',
         f'<text x="80" y="450" font-size="150" fill="{GLOW}" font-weight="800">{E(big)}<tspan font-size="64">{E(unit)}</tspan></text>']
    for i, (k, v) in enumerate(side[:2]):
        x = 620 + i * 310
        s.append(f'<text x="{x}" y="395" font-size="28" fill="{LIGHT}">{E(k)}</text>')
        s.append(f'<text x="{x}" y="450" font-size="{46 if len(v) <= 6 else 36}" fill="#fff" font-weight="800">{E(v)}</text>')
    s.append(f'<text x="80" y="570" font-size="22" fill="{GRAY}">{E(note)}</text></svg></div>')
    return "\n".join(s)


def _fig(title, inner, cap):
    return f'<div class="fig"><div class="ttl">{E(title)}</div>{inner}<div class="cap">{E(cap)}</div></div>'


def bars(title, rows, cap, fmt=lambda v: f"{v:,}", mx=None):
    """横棒（HTML。スマホでも文字が縮まない）。rows = [(ラベル, 値, 右端の文字, 目立たせるか)]"""
    full = mx is not None  # 満点が決まっている（％など）とき：線の枠＝100%
    mx = mx or max(v for _, v, _, _ in rows) or 1
    out = []
    for lab, val, sub, hot in rows:
        col = ACC if hot else (INK if val else GRAY)
        if full:
            barhtml = (f'<span class="track"><span class="bar" style="width:{100 * val / mx:.1f}%;background:{col}"></span></span>')
        else:
            w = 0 if not val else max(1.5, 62 * val / mx)
            barhtml = f'<span class="bar" style="width:{w:.1f}%;background:{col}"></span>'
        out.append(f'<div class="row"><div class="lab">{E(lab)}</div><div class="line">' + barhtml +
                   f'<span class="val">{E(fmt(val))}</span>'
                   + (f'<span class="sub{" hot" if hot else ""}">{E(sub)}</span>' if sub else "") + '</div></div>')
    return _fig(title, '<div class="bars">' + "".join(out) + "</div>", cap)


def stacked(title, parts, rows, total, cap):
    """積み上げ横棒。parts = [(凡例, 色)]、rows = [(ラベル, [値…], 合計の文字, 目立たせるか)]"""
    leg = "".join(f'<span><i style="background:{c}"></i>{E(n)}</span>' for n, c in parts)
    out = []
    for lab, vals, sub, hot in rows:
        segs = "".join(f'<span class="bar" style="width:{100 * v / total:.1f}%;background:{c}"></span>'
                       for (n, c), v in zip(parts, vals) if v)
        out.append(f'<div class="row"><div class="lab">{E(lab)}</div><div class="line">'
                   f'<span class="track stack">{segs}</span>'
                   f'<span class="val{" hot" if hot else ""}">{E(sub)}</span></div></div>')
    return _fig(title, f'<div class="legend">{leg}</div><div class="bars">' + "".join(out) + "</div>", cap)


def months(title, rows, cap, n=24):
    """月の帯（無料の期間と有料の期間）。rows = [(ラベル, 無料の月数 or None=ずっと, 注記)]"""
    leg = f'<span><i style="background:{INK}"></i>無料</span><span><i style="background:{LIGHT}"></i>続けるなら有料</span>'
    out = []
    for lab, free, note in rows:
        fw = 100 if free is None else 100 * free / n
        out.append(f'<div class="row"><div class="lab">{E(lab)}</div><div class="line stack">'
                   f'<span class="bar" style="width:{fw:.1f}%;background:{INK}"></span>'
                   + (f'<span class="bar" style="width:{100 - fw:.1f}%;background:{LIGHT}"></span>' if free is not None else "")
                   + f'</div><div class="fn">{E(note)}</div></div>')
    axis = '<div class="axis"><span>始めた日</span><span>1年</span><span>2年</span></div>'
    return _fig(title, f'<div class="legend">{leg}</div><div class="bars">' + "".join(out) + "</div>" + axis, cap)


def timeline(title, items, cap):
    """縦の時系列。items = [(いつ, 何をする, 目立たせるか)]"""
    hot_cls = ' class="hot"'
    body = "".join(f'<div{hot_cls if hot else ""}><b>{E(w)}</b><span>{E(t)}</span></div>' for w, t, hot in items)
    return _fig(title, f'<div class="tl">{body}</div>', cap)


# ---- 記事ごとの図 -------------------------------------------------------------
# 置き場所：("eye",) ＝アイキャッチ（本文の前）／("after", "見出しの書き出し") ＝その h2 の直後
#           ("before", "見出しの書き出し", "差し込む HTML（見出しごと）") ＝新しい節をその h2 の前に

FIGS = {
    "keiei/aoiro-shiroiro-chigai": [
        ("eye", eye("社長向け　税金とお金", "青色申告と白色申告の違い", "2027年分から、e-Tax＋電子帳簿等の要件で控除は最大",
                    "75", "万円", [("紙で申告すると", "最大10万円"), ("申請の期限", "3月15日")],
                    "控除の要件は国税庁の判定フローチャートで確かめてください（2026年12月23日確認）")),
        ("after", "結論：", bars("2027年分の控除と、白色と比べて減る税金の目安",
                                 [("白色申告", 0, "―", False), ("青色・紙で申告", 10, "税金 約2万円減", False),
                                  ("青色・複式簿記＋e-Tax", 65, "約13万円減", False), ("青色・e-Tax＋電子帳簿等", 75, "約15万円減", True)],
                                 "税率20%（所得税10%＋住民税10%）と仮定した筆者の概算。控除を使い切れる所得がある場合。右端の金額は年間の目安です。",
                                 fmt=lambda v: "0円" if not v else f"{v}万円")),
        ("after", "白色から青色に替えるなら", timeline("2027年分から青色にする人のスケジュール", [
            ("2027年1月から", "会計ソフトで複式簿記の帳簿をつけ始める（12月まで）", False),
            ("2027年3月15日まで", "2026年分の確定申告（白色）と一緒に、青色申告承認申請書を出す", True),
            ("2028年3月15日まで", "2027年分を、青色申告決算書とあわせて e-Tax で期限内に出す", False)],
            "1月16日以後に開業した人は、開業日から2か月以内に申請（国税庁 No.2070）。")),
    ],
    "keiei/kakutei-shinkoku-app": [
        ("eye", eye("個人事業主向け　確定申告", "確定申告アプリ4つの比較", "スマホで完結するか・2年間の料金・消費税の申告で",
                    "4", "選", [("2年間の実額", "11,800円〜"), ("点数の1位", "66.4点")],
                    "料金は各社の公式サイト（2026年11月時点）。点数は公式情報から筆者が機械的に計算")),
        ("after", "結論：", stacked("4つのアプリの点数（100点満点）と内訳",
                                   [("スマホでできる範囲（50）", INK), ("2年間の実額（30）", "#64748b"), ("消費税の申告（20）", LIGHT)],
                                   [("マネーフォワード クラウド確定申告", [50, 16.4, 0], "66.4点", True),
                                    ("freee会計（個人）", [50, 15.1, 0], "65.1点", False),
                                    ("タックスナップ", [50, 15.1, 0], "65.1点", False),
                                    ("やよいの青色申告 オンライン", [20, 30.0, 0], "50.0点", False)],
                                   100, "配点は「順位の付け方」の節のとおり。消費税の申告（20点）は4つとも0点：マネーフォワードとfreeeは最安プランでは使えず、タックスナップはプランごとの記載がなく、やよいはスマホでの作成・提出の案内がないため（下の表）。")),
        ("after", "4つの確定申告アプリの比較表", bars("申告書を作れるいちばん安いプランを、年払いで2年使ったときの合計（税抜）",
                                          [("やよいの青色申告 オンライン", 11800, "初年度無料（条件あり）", True),
                                           ("マネーフォワード クラウド確定申告", 21600, "パーソナルミニ", False),
                                           ("freee会計（個人）", 23520, "スターター", False),
                                           ("タックスナップ", 23520, "カンタンプラン", False)],
                                          "筆者の計算（2026年11月時点の公式料金）。やよいは初年度無料のキャンペーン（2027年3月15日までの申込み）を使った場合。",
                                          fmt=lambda v: f"{v:,}円")),
    ],
    "keiei/kaikei-soft-muryo": [
        ("eye", eye("社長向け　会計ソフト", "無料の会計ソフト", "無料で使える期間で比べた",
                    "8", "選", [("ずっと無料・法人", "決算書まで"), ("無料体験", "最大2か月")],
                    "2026年12月に各社の公式サイトで確認。ずっと無料・法人はフリーウェイ経理Lite")),
        ("after", "無料の会計ソフト8つの比較表", months("「無料」の期間の違い（最初の2年）", [
            ("ずっと無料（フリーウェイ経理Lite、やよいの白色申告 オンライン）", None, "フリーウェイは Windows だけ。やよいは白色申告の個人だけ"),
            ("1年無料（円簿会計、やよいの青色申告 オンライン）", 12, "2年目から、円簿は年11,500円から、やよいは年11,800円から（税抜）"),
            ("無料体験（弥生会計 Next）", 2, "最大2か月で、決算書の作成・出力はできない"),
            ("無料体験（マネーフォワード、freee会計）", 1, "約1か月。使えない機能が一部ある")],
            "本文の表をもとに作図。やよいの青色申告 オンラインの1年無料は条件あり（2027年3月15日までの申し込みなど）。トラストプラスは今は0円で、いつまでかの案内がないため図に入れていません。")),
    ],
}

GMAP_SECTION = (
    '<h2 id="chosa283">283の事務所を調べて分かったこと：半分は口コミ0件か、マップで見つからない</h2>\n'
    '    <p>私たちは2026年11月25日〜12月10日に、集客の分析レポートをお送りした税理士事務所283社（東京23区111社・東京の市部など48社・'
    '神奈川37社・千葉と埼玉18社・地方の大都市69社）について、Googleマップの口コミの数を数えました。数を確かめられた276社のうち、口コミが0件か、マップで見つからない事務所は145社（約53%）でした。</p>\n'
    + bars("口コミの数ごとの事務所の数（数えられた276社）",
           [("0件、またはマップで見つからない", 145, "約53%", True), ("1〜9件", 107, "約39%", False),
            ("10件以上", 24, "約9%", False)],
           "taXel 調べ（2026年11月25日〜12月10日）。「マップで見つからない」は、事務所名で探してもGoogleマップに出てこなかったもの。283社のうち7社は口コミの数を確かめられず、ここから外しました。私たちが集客の分析レポートをお送りした事務所で、全国の事務所の平均ではありません。事務所の名前は載せていません。",
           fmt=lambda v: f"{v}社")
    + '\n    <p>口コミが1件以上ある131社でも、件数の真ん中（中央値）は2件でした。3件以上ある事務所は、276社のうち62社（約22%）です。'
    '地域ごとに見ると、口コミ0件かマップで見つからない事務所の割合は、東京23区がいちばん高く、64%でした。</p>\n'
    + bars("口コミ0件か、マップで見つからない事務所の割合（地域別）",
           [("東京23区（108社）", 64, "69社", True), ("東京の市部など（48社）", 48, "23社", False),
            ("地方の大都市（66社）", 47, "31社", False), ("千葉・埼玉（17社）", 47, "8社", False), ("神奈川（37社）", 38, "14社", False)],
           "taXel 調べ。括弧の中は口コミの数を数えられた事務所の数。千葉・埼玉と神奈川は数が少ないので、傾向として見てください。",
           fmt=lambda v: f"{v}%", mx=100)
    + '\n    <p>私たちが調べた事務所の中では、口コミが3件あれば上位の約2割に入ります。口コミは順番を決める要素の1つ（知名度）で、件数だけで順番が決まるわけではありませんが、1件目を集める価値は大きいと言えます。次の手順4で、Googleのルールに沿った頼み方をまとめます。</p>\n\n    '
)

FIGS["column/zeirishi-google-map"] = [
    ("eye", eye("税理士向け　集客", "税理士事務所のGoogleマップ", "口コミを数えた276の事務所のうち、0件かマップで見つからない",
                "53", "%", [("口コミ3件以上", "約22%"), ("東京23区では", "64%")],
                "taXel 調べ（2026年11月25日〜12月10日・集客の分析レポートをお送りした事務所）")),
    ("before", "手順4：", GMAP_SECTION),
    ("after", "手順5：", bars("千代田区で、上位20件の口コミ数の中央値", [
        ("駅名＋税理士（1つ目の駅）", 2, "", False), ("駅名＋税理士（2つ目の駅）", 7.5, "", False), ("区名＋税理士", 24.5, "", True)],
        "筆者調べ（2026年11月5日・広告を除くGoogleマップの上位20件）。",
        fmt=lambda v: f"{v:g}件")),
]


def apply(h, figs):
    h = re.sub(r"\n?<!--p2:(\w+)-->.*?<!--/p2:\1-->", "", h, flags=re.S)
    for i, spec in enumerate(figs):
        name = f"f{i}"
        if spec[0] == "eye":
            blk = f"\n<!--p2:{name}-->{spec[1]}<!--/p2:{name}-->"
            m = re.search(r'\n\s*<div class="(?:reveal )?article', h)
            if not m:
                raise ValueError("本文が見つかりません")
            h = h[:m.start()] + blk + h[m.start():]
            continue
        kind, head, blk_html = spec
        hs = [m for m in re.finditer(r"<h2\b[^>]*>(.*?)</h2>", h, re.S)
              if html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip().startswith(head)]
        if len(hs) != 1:
            raise ValueError(f"見出し「{head}」が {len(hs)} 個")
        m = hs[0]
        blk = f"<!--p2:{name}-->{blk_html}<!--/p2:{name}-->"
        h = h[:m.end()] + "\n" + blk + h[m.end():] if kind == "after" else h[:m.start()] + blk + h[m.start():]
    return h


def main():
    dry = "--dry" in sys.argv
    outs = []
    for slug, figs in FIGS.items():
        f = os.path.join(ROOT, slug, "index.html")
        h = open(f, encoding="utf-8").read()
        try:
            outs.append((f, apply(h, figs)))
        except ValueError as e:
            sys.exit(f"{slug}: {e}")
    if not dry:
        for f, h in outs:
            open(f, "w", encoding="utf-8", newline="").write(h)
    print(f"{len(outs)} 本に図を入れました（{'試し' if dry else '書き込み済み'}）")


if __name__ == "__main__":
    main()
