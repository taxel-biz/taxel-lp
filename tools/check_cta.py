"""記事の導線ルールを確かめる（設計書 deliverables/seo_taxel_20261127/08 §5-4・5-5）。

  python tools/check_cta.py     # column/ と keiei/ の記事を全部確かめる（push 前）

ルール
- R1 /column/（税理士向け）にアフィリのリンク（a8.net・moshimo.com）を入れない
- R2 /keiei/（社長向け）に /shukyaku/・/karte/ へのリンクを入れない
- R3 <meta name="taxel:cta" content="shukyaku|karte"> を宣言した /column/ 記事は、
     /<行き先>/?from=column_<slug>_top（最初の <h2 より前）と _bottom をそれぞれちょうど1つ
- R4 宣言した記事は /assets/js/track.js を読み、インラインの var TARGETS を持たない
宣言の無い /column/ 記事には R3・R4 をかけない（既存記事は3段目で直す）。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK_TAG = '<script src="/assets/js/track.js" defer></script>'
COMMENT = re.compile(r"<!--.*?-->", re.S)
# プロトコル省略（//px.a8.net）も拾う
# ホスト名が a8.net・moshimo.com（またはそのサブドメイン）のときだけ。パスに名前が出るだけのリンクは拾わない
AFFILIATE = re.compile(r"(?:https?:)?//(?:[\w-]+\.)*(?:a8\.net|moshimo\.com)(?=[/:?#\"'\s>]|$)", re.I)
# 引用符の種類・taxel.biz の絶対URL（プロトコル省略も）を拾う
LP_LINK = re.compile(r"""href\s*=\s*["']?(?:(?:https?:)?//(?:www\.)?taxel\.biz)?/(shukyaku|karte)(?:[/"'?#\s>]|$)""", re.I)
META = re.compile(r"<meta\s[^>]*>", re.I)
ATTR = re.compile(r"""([\w:-]+)\s*=\s*["']([^"']*)["']""")


def declared_route(html):
    """<meta name="taxel:cta" content="…"> の content（属性の順番は問わない）。無ければ None"""
    for tag in META.findall(html):
        a = {k.lower(): v for k, v in ATTR.findall(tag)}
        if a.get("name") == "taxel:cta":
            return a.get("content", "")
    return None


def check_html(rel_path, html):
    errs = []
    html = COMMENT.sub("", html)  # コメントの中のリンク・script は数えない
    parts = rel_path.replace("\\", "/").split("/")
    kind, slug = parts[0], (parts[1] if len(parts) > 2 else "")

    if kind == "column" and AFFILIATE.search(html):
        errs.append(f"{rel_path}: R1 /column/ にアフィリのリンクがある")
    if kind == "keiei" and LP_LINK.search(html):
        errs.append(f"{rel_path}: R2 /keiei/ に /shukyaku/ か /karte/ へのリンクがある")

    route = declared_route(html)
    if kind != "column" or route is None:
        return errs
    if route not in ("shukyaku", "karte"):
        errs.append(f"{rel_path}: R3 taxel:cta の行き先が不明（{route}）")
        return errs
    first_h2 = html.find("<h2")
    for pos in ("top", "bottom"):
        href = f'href="/{route}/?from=column_{slug}_{pos}"'
        n = html.count(href)
        if n != 1:
            errs.append(f"{rel_path}: R3 {href} が {n} 件（1件のはず）")
        elif pos == "top" and (first_h2 == -1 or html.find(href) > first_h2):
            errs.append(f"{rel_path}: R3 冒頭の CTA が最初の <h2> より後ろにある")
    if TRACK_TAG not in html:
        errs.append(f"{rel_path}: R4 {TRACK_TAG} が無い")
    if "var TARGETS" in html:
        errs.append(f"{rel_path}: R4 インラインの計測（var TARGETS）が残っている")
    return errs


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Windows の端末で文字化けしないように
    except Exception:
        pass
    pages = sorted(ROOT.glob("column/*/index.html")) + sorted(ROOT.glob("keiei/*/index.html"))
    errs = []
    for p in pages:
        errs += check_html(p.relative_to(ROOT).as_posix(), p.read_text(encoding="utf-8"))
    if errs:
        print("\n".join(errs))
        print(f"NG：{len(errs)} 件")
        return 1
    print(f"OK：{len(pages)} ページ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
