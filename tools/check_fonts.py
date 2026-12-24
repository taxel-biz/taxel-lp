# -*- coding: utf-8 -*-
"""サイトのフォントがそろっているかを確かめる（2026-12-24 Takeru「サイトのフォントはそろえるようにしよう」）。

  python tools/check_fonts.py          # push 前に。NG があれば終了コード1
  python tools/check_fonts.py --test   # この検査自体のテスト

決まり（memory: project_taxel_lp_css_build_20261119.md）
- F1 Webフォントを読み込まない（fonts.googleapis.com・fonts.gstatic.com・@import・url() のフォント）。
     @font-face は "Taxel YuGothic" に local() の Medium・Bold を当てる2つだけ
- F2 font-family（と font の一括指定）は、決まった1つの指定（STACK）・inherit・等幅（先頭が等幅の書体）だけ。
     var(--x) は、その変数の定義が全部この決まりを満たすこと。読み取れない書き方は NG にする
- F3 全ページが、F1 の @font-face を持つ tw-*.css を <link> で読むか、自前で @font-face と STACK を持つ
CSS とページのコメントの中は見ない。assets/ の CSS は全部見る。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STACK = '-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Taxel YuGothic",Meiryo,sans-serif'
SKIP_DIRS = {"_preview_figs", "node_modules", ".git", "netlify"}
MONO_FIRST = {"ui-monospace", "sfmono-regular", "menlo", "consolas", "monaco", "monospace", "courier", "couriernew"}
COMMENTS = re.compile(r"/\*.*?\*/|<!--.*?-->", re.S)
WEBFONT = re.compile(r"fonts\.googleapis\.com|fonts\.gstatic\.com|@import\b|url\([^)]*\.(?:woff2?|ttf|otf|eot)\b", re.I)
VAL = r"((?:[^;}\"'<>]|\"[^\"]*\"|'[^']*')+)"
FAMILY = re.compile(r"(?<![\w-])font-family\s*:\s*" + VAL, re.I)
SHORT = re.compile(r"(?<![\w-])font\s*:\s*" + VAL, re.I)
VARDEF = re.compile(r"--([\w-]+)\s*:\s*" + VAL)
FACE = re.compile(r"@font-face\s*{([^}]*)}", re.I)
SIZE = (r"(?:[\d.]+(?:px|pt|pc|rem|em|ex|ch|%|vw|vh|vmin|vmax|cm|mm|in|q)|xx-small|x-small|small|medium|large|"
        r"x-large|xx-large|xxx-large|smaller|larger|calc\([^)]*\)|var\([^)]*\))")
SHORT_RE = re.compile(r"^(?:(?:normal|italic|oblique|bold|bolder|lighter|small-caps|\d{3}|var\([^)]*\))\s+)*"
                      + SIZE + r"(?:\s*/\s*\S+)?\s+(.+)$", re.I)
KEYWORD_ONLY = {"inherit", "caption", "icon", "menu", "message-box", "small-caption", "status-bar"}
FACE_OK = [
    re.compile(r'^font-family\s*:\s*["\']?Taxel YuGothic["\']?\s*;?\s*src\s*:\s*local\(["\']?Yu Gothic Medium["\']?\)\s*,\s*local\(["\']?YuGothic-Medium["\']?\)\s*;?\s*font-weight\s*:\s*100\s+500\s*;?\s*$', re.I),
    re.compile(r'^font-family\s*:\s*["\']?Taxel YuGothic["\']?\s*;?\s*src\s*:\s*local\(["\']?Yu Gothic Bold["\']?\)\s*,\s*local\(["\']?YuGothic-Bold["\']?\)\s*;?\s*font-weight\s*:\s*600\s+900\s*;?\s*$', re.I),
]


def norm(v):
    """書体名ごとに比べる。名前の中の空白は1つに（"mono space" と monospace を同じにしない）"""
    v = re.sub(r"\s*!\s*important\s*$", "", v.strip(), flags=re.I)
    return ",".join(re.sub(r"\s+", " ", x.strip().strip("'\"").strip()) for x in v.split(","))


def faces_ok(text):
    faces = [f.strip() for f in FACE.findall(text)]
    return len(faces) == 2 and all(any(FACE_OK[i].search(f) for f in faces) for i in range(2))


def family_ok(v, defs, depth=0):
    v = re.sub(r"\s*!\s*important\s*$", "", v.strip(), flags=re.I).strip()
    m = re.fullmatch(r"var\(\s*--([\w-]+)\s*(?:,\s*(.+))?\)", v, re.S)
    if m:
        if depth > 5:
            return False
        vals = defs.get(m.group(1), [])
        if not vals:
            return m.group(2) is not None and family_ok(m.group(2), defs, depth + 1)
        return all(family_ok(x, defs, depth + 1) for x in vals) and (m.group(2) is None or family_ok(m.group(2), defs, depth + 1))
    n = norm(v)
    if n in (norm(STACK), "inherit"):
        return True
    return n.split(",")[0].lower().replace(" ", "") in MONO_FIRST and " " not in n.split(",")[0].strip().lower().replace("courier new", "couriernew").replace("sfmono-regular", "")


GLOBAL_DEFS = {}


def collect_defs(text):
    for k, v in VARDEF.findall(FACE.sub("", COMMENTS.sub("", text))):
        GLOBAL_DEFS.setdefault(k, []).append(v)


def check_text(text):
    errs = []
    text = COMMENTS.sub("", text)
    if FACE.findall(text) and not faces_ok(text):
        errs.append("F1 決まり以外の @font-face（Taxel YuGothic の Medium・Bold を local() で当てる2つだけ）")
    body = FACE.sub("", text)
    w = WEBFONT.search(body)
    if w:
        errs.append(f"F1 Webフォントの読み込みがあります: {w.group(0)}")
    defs = {k: list(v) for k, v in GLOBAL_DEFS.items()}  # ほかのファイルの定義も合わせて見る
    for k, v in VARDEF.findall(body):
        defs.setdefault(k, []).append(v)
    for v in FAMILY.findall(body):
        if not family_ok(v, defs):
            errs.append(f"F2 決まり以外の font-family: {v.strip()[:80]}")
    for v in SHORT.findall(body):
        v = re.sub(r"\s*!\s*important\s*$", "", v.strip(), flags=re.I)
        if v.lower() in KEYWORD_ONLY:
            if v.lower() != "inherit":
                errs.append(f"F2 端末の書体を使う font 一括指定: {v}")
            continue
        m = SHORT_RE.match(v)
        if not m:
            errs.append(f"F2 読み取れない font 一括指定: {v[:80]}")
        elif not family_ok(m.group(1), defs):
            errs.append(f"F2 決まり以外の font 一括指定: {v[:80]}")
    return errs


def page_has_font(t, css_ok):
    t = COMMENTS.sub("", t)
    links = []
    for tag in re.findall(r"<link\b[^>]*>", t, re.I):
        rel = re.search(r'(?<![\w-])rel\s*=\s*["\']([^"\']*)["\']', tag, re.I)
        href = re.search(r'(?<![\w-])href\s*=\s*["\'](/assets/css/tw-[a-z0-9-]+\.css)["\']', tag, re.I)
        media = re.search(r'(?<![\w-])media\s*=\s*["\']([^"\']*)["\']', tag, re.I)
        if media and media.group(1).strip().lower() not in ("", "all", "screen"):
            continue  # 印刷用などは画面に効かない
        if re.search(r'(?<![\w-])disabled(?![\w-])', tag, re.I):
            continue
        if rel and "stylesheet" in rel.group(1).lower().split() and href:
            links.append("assets/css/" + href.group(1).rsplit("/", 1)[-1])
    if any(css_ok.get(x) for x in links):
        return True
    styles = " ".join(re.findall(r"<style\b[^>]*>(.*?)</style>", t, re.S | re.I))  # 自前の指定は <style> の中だけ数える
    if not faces_ok(styles):
        return False
    sdefs = {}
    for k, v in VARDEF.findall(FACE.sub("", styles)):
        sdefs.setdefault(k, []).append(v)

    def is_stack(v):
        m = re.fullmatch(r"var\(\s*--([\w-]+)\s*(?:,.*)?\)", v.strip(), re.S)
        if m:
            return bool(sdefs.get(m.group(1))) and all(norm(x) == norm(STACK) for x in sdefs[m.group(1)])
        return norm(v) == norm(STACK)
    return any(is_stack(v) for v in FAMILY.findall(FACE.sub("", styles)))


def run():
    ng = 0
    css_ok = {}
    files = sorted((ROOT / "assets").rglob("*.css"))
    pages_all = [f for f in sorted(ROOT.rglob("*.html"))
                 if not (SKIP_DIRS & set(f.relative_to(ROOT).parts) or f.name.startswith("google"))]
    for c in files:
        collect_defs(c.read_text(encoding="utf-8"))
    for c in files:
        t = c.read_text(encoding="utf-8")
        css_ok[c.relative_to(ROOT).as_posix()] = c.name.startswith("tw-") and faces_ok(COMMENTS.sub("", t))
        for e in check_text(t):
            print(f"{c.relative_to(ROOT)}: {e}")
            ng += 1
    pages = 0
    for f in pages_all:
        pages += 1
        t = f.read_text(encoding="utf-8")
        errs = check_text(t)
        if not page_has_font(t, css_ok):
            errs.append("F3 フォントの指定がありません（決まりの tw-*.css を読むか、自前の @font-face と STACK を持つ）")
        for e in errs:
            print(f"{f.relative_to(ROOT)}: {e}")
            ng += 1
    if ng:
        print(f"NG：{ng} 件")
        sys.exit(1)
    print(f"OK：{pages} ページ（フォントはそろっています）")


def selftest():
    bad = [
        'p{font:14pt Arial,sans-serif}', 'p{font:medium Arial,sans-serif}', 'p{font:italic 14px / 1.5 Arial,sans-serif}',
        'p{font-family:Arial,monospace}', 'p{font-family:"not-monospace"}', 'p{font-family:"Noto Sans JP"}',
        ':root{--body:Arial}p{font-family:var(--body)}.o{--body:inherit}', 'p{font-family:"Taxel YuGothic"}',
        '@font-face{font-family:"Taxel YuGothic";src:url("https://example.com/f.ttf")}',
        '<link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">', 'p{font:caption}',
        'p{font:700 14px/1.5 Inter,sans-serif}', 'p{font:14px var(--bad)}', 'p{font-family:"mono space"}',
    ]
    good = [
        "<p style='font-family: inherit'>本文</p>", 'p{font-family:inherit !IMPORTANT}',
        ':root{--body:inherit}p{font-family:var( --body )}', 'p{font-family:var(--x, inherit)}',
        '/* 以前は font-family: Arial */ p{font-family:inherit}', 'code{font-family:ui-monospace,Menlo,monospace}',
        'p{font:800 10px/1 ' + STACK + '}', 'p{font-family:' + STACK + '}',
    ]
    fails = [b for b in bad if not check_text(b)] + [g for g in good if check_text(g)]
    # ほかのファイルの変数：CSS に --body:Arial があれば、ページの var(--body, inherit) は NG
    GLOBAL_DEFS.clear(); collect_defs(":root{--body:Arial}")
    if not check_text("p{font-family:var(--body, inherit)}"):
        fails.append("別ファイルの変数")
    GLOBAL_DEFS.clear()
    # F3：preload の link は数えない／<style> の外の文字列は数えない
    ok_css = {"assets/css/tw-site.css": True}
    if page_has_font('<link rel="preload" href="/assets/css/tw-site.css">', ok_css):
        fails.append("preload の link")
    if page_has_font('<link rel="stylesheet" media="print" href="/assets/css/tw-site.css">', ok_css):
        fails.append("print の link")
    if faces_ok('@font-face{font-style:italic;font-family:"Taxel YuGothic";src:local("Yu Gothic Medium"),local("YuGothic-Medium");font-weight:100 500}'
                '@font-face{font-family:"Taxel YuGothic";src:local("Yu Gothic Bold"),local("YuGothic-Bold");font-weight:600 900}'):
        fails.append("余分な記述の @font-face")
    if not page_has_font('<link rel="stylesheet" href="/assets/css/tw-site.css">', ok_css):
        fails.append("stylesheet の link")
    for x in fails:
        print("テスト失敗:", x, check_text(x))
    print("テスト OK" if not fails else f"テスト NG：{len(fails)} 件")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    selftest() if "--test" in sys.argv else run()
