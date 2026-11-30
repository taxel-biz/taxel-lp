// トップの転送（2段目 2026-11-29）：前のトップにあった中身は /karte/ に移した。営業リンクと古いアンカーはそちらへ。
//   python -m http.server 8765 --bind 127.0.0.1  （taxel-lp で）
//   PW=<playwright のパス> node tools/test_top_redirect.js
const assert = require("assert");
const { chromium } = require(process.env.PW || "playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";

const CASES = [
  ["/", "/"],                                              // ふつうのトップはそのまま
  ["/?v=R&p=Y&f=mori-kaikei#demo", "/karte/?v=R&p=Y&f=mori-kaikei#demo"],   // 営業の短縮リンクの行き先
  ["/?v=H", "/karte/?v=H"],
  ["/?v=", "/karte/?v="],                                  // 値が空でも v があれば /karte/（Codex 1回目）
  ["/#pricing", "/karte/#pricing"],
  ["/#features", "/karte/#features"],
  ["/#faq", "/karte/#faq"],
  ["/#contact", "/#contact"],                              // お問い合わせはトップに残る
  ["/?v=A&f=x", "/lp/a/?v=A&f=x"],                         // 型別LPへの転送は今のまま
  ["/?from=top_test", "/?from=top_test"],                  // v が無いクエリはそのまま
];

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 375, height: 812 } });
  let n = 0;
  for (const [from, to] of CASES) {
    const p = await ctx.newPage();
    await p.route(/googletagmanager|fonts\.|unpkg/, r => r.abort());
    await p.goto(BASE + from, { waitUntil: "load" });
    await p.waitForTimeout(400);
    const u = new URL(p.url());
    assert.strictEqual(u.pathname + u.search + u.hash, to, from + " → " + to);
    await p.close(); n++;
  }
  // /karte/ に着いたら、営業の型で見出しが変わる（前のトップと同じ）・アンカーの節がある
  const p = await ctx.newPage();
  await p.route(/googletagmanager|fonts\.|unpkg/, r => r.abort());
  await p.goto(BASE + "/?v=H#demo", { waitUntil: "load" });
  await p.waitForURL(/\/karte\//);
  await p.waitForLoadState("load");
  const h = await p.evaluate(() => document.getElementById("demo-h").textContent);
  assert.ok(h.includes("担当者が変わっても"), "?v=H の見出し: " + h);
  for (const id of ["demo", "flow", "features", "pricing", "security", "faq", "voice", "contact"]) {
    assert.ok(await p.evaluate(i => !!document.getElementById(i), id), "/karte/ に #" + id);
  }
  await p.close(); n++;
  // フォームに from を引き継ぐ（Codex 1回目）：/karte/?from=top_card の資料フォーム・相談フォーム
  const q = await ctx.newPage();
  await q.route(/googletagmanager|fonts\.|unpkg/, r => r.abort());
  await q.goto(BASE + "/karte/?from=top_card", { waitUntil: "load" });
  const vals = await q.evaluate(() => [...document.querySelectorAll('form input[name="from"]')].map(i => i.value));
  assert.ok(vals.length >= 2 && vals.every(v => v === "top_card"), "from: " + JSON.stringify(vals));
  await q.goto(BASE + "/karte/?from=%3Cscript%3E", { waitUntil: "load" });
  const bad = await q.evaluate(() => [...document.querySelectorAll('form input[name="from"]')].map(i => i.value));
  assert.ok(bad.every(v => v === ""), "形式に合わない from は入れない: " + JSON.stringify(bad));
  await q.close(); n++;
  // 入口の from はページをまたいでも残る（Codex 2回目）：/karte/?from=top_card → トップのフォーム／資料ページ
  const ctx2 = await b.newContext({ viewport: { width: 375, height: 812 } });
  const r = await ctx2.newPage();
  await r.route(/googletagmanager|fonts\.|unpkg/, x => x.abort());
  const formVals = () => r.evaluate(() => [...document.querySelectorAll("form")].map(f => [
    (f.querySelector('input[name="from"]') || {}).value, (f.querySelector('input[name="entry_from"]') || {}).value]));
  await r.goto(BASE + "/karte/?from=top_card", { waitUntil: "load" });
  await r.goto(BASE + "/#contact", { waitUntil: "load" });
  assert.deepStrictEqual(await formVals(), [["", "top_card"]], "トップのフォーム");
  await r.goto(BASE + "/download/?from=karte_fv", { waitUntil: "load" });
  assert.deepStrictEqual(await formVals(), [["karte_fv", "top_card"]], "資料ページのフォーム");
  await ctx2.close(); n++;
  // /keiei/ は全ページ、スマホ（375px）でもお問い合わせが1画面目に・横にスクロールせずに見える（Codex 3回目）
  const fs = require("fs"), path = require("path");
  const root = path.resolve(__dirname, "..");
  // Python 側（keiei/**/*.html）と同じく再帰的に全部の HTML を列挙する（Codex 6回目）
  const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : (e.name.endsWith(".html") ? [path.join(d, e.name)] : []));
  const keiei = walk(path.join(root, "keiei")).map(f => path.relative(root, f).split(path.sep).join("/")).sort();
  assert.ok(keiei.length > 0, "/keiei/ のページが見つからない");
  console.log("  /keiei/ のスマホ検査：" + keiei.length + " ページ");
  const ctx3 = await b.newContext({ viewport: { width: 375, height: 812 } });
  const k = await ctx3.newPage();
  await k.route(/googletagmanager|fonts\.|unpkg|a8\.net|moshimo/, x => x.abort());
  const hidden = [];
  for (const f of keiei) {
    await k.goto(BASE + "/" + f.replace(/index\.html$/, ""), { waitUntil: "load" });
    await k.waitForTimeout(150);
    // 検査するリンク＝ヘッダーの中の /#contact。合格したリンクに印を付け、同じリンクを押す（Codex 6回目）
    // 合格の条件：画面内／自分と祖先が透明・非表示でない／はみ出しを切る祖先（overflow が visible 以外）の表示領域に矩形が収まる／
    //            中心と四隅寄りの5点（抜き取り）がリンク自身に当たる＝その5点では重なりが見つからない（全面の保証ではない）
    // 保証の範囲：overflow による切り取りと、上の5点での重なりまで。変形・zoom・clip-path・mask がある形は測らずに不合格にする。
    //   保証しないもの：pointer-events:none の重なり（elementFromPoint が素通りする）、0 より大きい薄い透明度。見た目はスクリーンショットで別に確かめる
    const ok = await k.evaluate(() => [...document.querySelectorAll('header a[href="/#contact"]')].some(a => {
      const b = a.getBoundingClientRect();
      if (!(b.width > 0 && b.height > 0 && b.left >= 0 && b.right <= innerWidth && b.top >= 0 && b.bottom <= innerHeight)) return false;
      for (let e = a; e; e = e.parentElement) {
        const cs = getComputedStyle(e);
        if (parseFloat(cs.opacity) === 0 || cs.visibility === "hidden" || cs.display === "none") return false;
        // 変形（transform）された祖先があると、画面座標と client* の寸法がずれて切り取りを正しく測れない＝失敗にする（Codex 8回目）
        if (["transform", "scale", "rotate", "translate"].some(k => cs[k] && cs[k] !== "none")) return false;  // 個別の変形プロパティも（Codex 9回目）
        // zoom（寸法がずれる）と、clip-path・mask（overflow 以外の切り取り）も、測れない形として不合格（Codex 10回目）
        if (cs.zoom && cs.zoom !== "normal" && parseFloat(cs.zoom) !== 1) return false;
        if ((cs.clipPath && cs.clipPath !== "none") || (cs.maskImage && cs.maskImage !== "none") || (cs.webkitMaskImage && cs.webkitMaskImage !== "none")) return false;
        if (e !== a && (cs.overflowX !== "visible" || cs.overflowY !== "visible")) {
          // 切り取りは枠線とスクロールバーの内側（clientLeft/Top・clientWidth/Height）で起きる。切る軸ごとに確かめる
          const r = e.getBoundingClientRect();
          const L = r.left + e.clientLeft, T = r.top + e.clientTop, R = L + e.clientWidth, B = T + e.clientHeight;
          if (cs.overflowX !== "visible" && (b.left < L - 0.5 || b.right > R + 0.5)) return false;
          if (cs.overflowY !== "visible" && (b.top < T - 0.5 || b.bottom > B + 0.5)) return false;
        }
      }
      const pts = [[0.5, 0.5], [0.1, 0.2], [0.9, 0.2], [0.1, 0.8], [0.9, 0.8]];
      if (!pts.every(([x, y]) => { const hit = document.elementFromPoint(b.left + b.width * x, b.top + b.height * y); return !!hit && (hit === a || a.contains(hit)); })) return false;
      a.setAttribute("data-qa-contact", "1");
      return true;
    }));
    if (!ok) { hidden.push(f); continue; }
    // 実際に押して、トップのお問い合わせに移る（全ページ）
    await k.locator('a[data-qa-contact="1"]').first().click({ noWaitAfter: false });
    try { await k.waitForURL(u => new URL(u).pathname === "/" && new URL(u).hash === "#contact", { timeout: 5000 }); }
    catch (e) { hidden.push(f + "（押しても移らない）"); }
  }
  assert.deepStrictEqual(hidden, [], "スマホで見えないページ");
  await ctx3.close(); n++;

  // ボタンのクリック → cta_click に行き先と from が載る（/shukyaku/・/yoyaku/ はこれで数える）（Codex 4回目）
  const ctx4 = await b.newContext({ viewport: { width: 1366, height: 900 } });
  const c = await ctx4.newPage();
  await c.route(/googletagmanager|fonts\.|unpkg/, x => x.abort());
  const clicked = async (page, sel) => {
    await c.goto(BASE + page, { waitUntil: "load" });
    await c.waitForFunction(() => document.readyState === "complete");
    await c.evaluate(() => { window.__nav = 0; addEventListener("click", e => { e.preventDefault(); }, false); });
    await c.locator(sel).first().click();
    return c.evaluate(() => (window.dataLayer || []).filter(x => x[0] === "event" && x[1] === "cta_click").map(x => [x[2].link_url, x[2].from]));
  };
  assert.deepStrictEqual(await clicked("/", 'a[href="/shukyaku/?from=top_card"]'), [["/shukyaku/", "top_card"]], "トップ→集客改善");
  assert.deepStrictEqual(await clicked("/", 'a[href="/karte/?from=top_card"]'), [["/karte/", "top_card"]], "トップ→カルテ");
  assert.deepStrictEqual(await clicked("/karte/", 'a[href="/yoyaku/?from=karte_fv"]'), [["/yoyaku/", "karte_fv"]], "カルテ→デモ予約");
  assert.deepStrictEqual(await clicked("/karte/", 'a[href="/download/?from=karte_bottom"]'), [["/download/", "karte_bottom"]], "カルテ→資料");
  n++;

  // 相談内容を選ばないと送れない（トップ・/karte/）（Codex 4回目）
  for (const page of ["/", "/karte/"]) {
    await c.goto(BASE + page, { waitUntil: "load" });
    const res = await c.evaluate(() => {
      const f = document.querySelector('form[name="contact"]');
      f.querySelector('[name="お名前"]').value = "テスト";
      f.querySelector('[name="メールアドレス"]').value = "test@example.com";
      let sent = false;
      f.addEventListener("submit", e => { sent = true; e.preventDefault(); });
      f.requestSubmit();
      return { sent, missing: f.querySelector('select[name="ご相談内容"]').validity.valueMissing };
    });
    assert.deepStrictEqual(res, { sent: false, missing: true }, page + " 未選択で送信されない");
    // 選べば送信（submit イベント）まで進む
    const res2 = await c.evaluate(() => {
      const f = document.querySelector('form[name="contact"]');
      const s = f.querySelector('select[name="ご相談内容"]'); s.selectedIndex = 1;
      let sent = false;
      f.addEventListener("submit", e => { sent = true; e.preventDefault(); });
      f.requestSubmit();
      return sent;
    });
    assert.strictEqual(res2, true, page + " 選べば送信に進む");
  }
  n++;
  await ctx4.close();
  await b.close();
  console.log("OK: top redirect " + n + " tests");
})().catch(e => { console.error("FAIL:", e.message); process.exit(1); });
